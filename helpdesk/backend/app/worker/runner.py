"""Runtime orchestration. Handlers run outside claim/heartbeat/ack transactions."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass
import hashlib
from threading import Event, Thread
from typing import Any
import uuid

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.worker.config import WorkerConfig, verify_database
from app.worker import job_repository as repository
from app.worker.scheduler import Scheduler


class JobFailure(Exception):
    def __init__(self, code: str, *, retryable: bool):
        if code not in repository.ERROR_CODES:
            raise ValueError('Invalid safe job error code')
        super().__init__(code)
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class JobContext:
    claim: repository.Claim
    cancelled: Event
    encoder: Any


class Worker:
    def __init__(self, engine: Engine, config: WorkerConfig, *, warmup: Callable[[], Any],
                 handlers: Mapping[str, Callable[[JobContext], None]] | None = None,
                 scheduler: Scheduler | None = None):
        self.engine = engine
        self.config = config
        self.warmup = warmup
        self.handlers = dict(handlers or {})
        self.scheduler = scheduler or Scheduler({'BATCH': config.batch_seconds,
                                                'SLA_SCAN': config.sla_scan_seconds,
                                                'RESOURCE_RESCAN': config.resource_rescan_seconds})
        self.owner = uuid.uuid4().hex
        self.ready = False
        self.warmup_count = 0
        self.encoder = None
        self._singleton = None
        self._lock_name = None
        self._connection_id = None
        self._closed = False
        self.iterations = 0
        self.claims = 0
        self.acks = 0
        self.failures = 0
        self.lost_claims = 0
        self.heartbeats = 0
        self.terminal_recovery_errors = 0

    def start(self) -> None:
        if self.ready:
            return
        if self._closed:
            raise RuntimeError('WORKER_CLOSED')
        verify_database(self.engine, self.config)
        lock_name = 'helpdesk-worker-' + hashlib.sha256(self.config.schema_name.encode()).hexdigest()[:32]
        self._lock_name = lock_name
        self._singleton = self.engine.connect()
        try:
            acquired = self._singleton.execute(text('SELECT GET_LOCK(:name, 0)'), {'name': lock_name}).scalar_one()
            self._singleton.commit()
            if acquired != 1:
                raise RuntimeError('WORKER_ALREADY_RUNNING')
            self._connection_id = self._singleton.exec_driver_sql('SELECT CONNECTION_ID()').scalar_one()
            self._singleton.commit()
            self.encoder = self.warmup()
            self.warmup_count += 1
            verify_database(self.engine, self.config)
            self._assert_singleton()
            self.ready = True
        except BaseException:
            self.close()
            raise

    def _assert_singleton(self) -> None:
        # Probe the original session too: reconnecting a different pooled session
        # after server loss must not silently resume without the singleton lock.
        held = self._singleton.execute(text('SELECT IS_USED_LOCK(:name) = CONNECTION_ID()'),
                                       {'name': self._lock_name}).scalar_one()
        self._singleton.commit()
        if held != 1:
            raise RuntimeError('WORKER_SINGLETON_LOST')

    def _heartbeat(self, claim: repository.Claim, stop: Event, lost: Event) -> None:
        while not stop.wait(self.config.heartbeat_seconds):
            try:
                with self.engine.begin() as connection:
                    holder = connection.execute(text('SELECT IS_USED_LOCK(:name)'), {'name': self._lock_name}).scalar_one()
                    current = holder == self._connection_id and repository.heartbeat(connection, claim, self.config.lease_seconds)
                if not current:
                    lost.set()
                    return
                self.heartbeats += 1
            except Exception:
                lost.set()
                return

    def run_once(self) -> bool:
        if not self.ready:
            raise RuntimeError('WORKER_NOT_READY')
        self.scheduler.tick()
        self.iterations += 1
        try:
            if not self.handlers:
                return False  # Unimplemented business jobs remain untouched.
            self._assert_singleton()
            with self.engine.begin() as connection:
                repository.recover_expired(connection, tuple(self.handlers), self.config.max_attempts)
            self._recover_terminal()
            with self.engine.begin() as connection:
                claim = repository.claim_next(connection, self.owner, tuple(self.handlers),
                                              self.config.lease_seconds, self.config.max_attempts)
            if claim is None:
                return False
            self.claims += 1
            stop, lost = Event(), Event()
            heartbeat = Thread(target=self._heartbeat, args=(claim, stop, lost), name='job-heartbeat', daemon=False)
            heartbeat.start()
            error = None
            try:
                self.handlers[claim.type](JobContext(claim, lost, self.encoder))
            except JobFailure as failure:
                error = (failure.code, failure.retryable)
            except Exception:
                error = ('HANDLER_ERROR', True)
            finally:
                stop.set()
                heartbeat.join()
            if lost.is_set():
                self.lost_claims += 1
                return True
            self._assert_singleton()
            with self.engine.begin() as connection:
                if error is None:
                    updated = repository.acknowledge(connection, claim)
                else:
                    updated = repository.fail(connection, claim, error[0], retryable=error[1],
                                              max_attempts=self.config.max_attempts,
                                              backoff=self.config.retry_backoff_seconds)
            if not updated:
                self.lost_claims += 1
            elif error is None:
                self.acks += 1
            else:
                self.failures += 1
            return True
        finally:
            if self.handlers:
                self._recover_terminal()
            self.scheduler.tick()

    def _recover_terminal(self) -> None:
        supported = tuple(name for name, handler in self.handlers.items() if callable(getattr(handler, 'terminal', None)))
        if not supported:
            return
        with self.engine.connect() as connection:
            pending = repository.failed_pending(connection, supported)
        for claim in pending:
            try:
                self.handlers[claim.type].terminal(claim)
            except Exception:
                # No raw exception/secret is exposed. The durable job remains
                # visible, so a later iteration/restart retries this callback.
                self.terminal_recovery_errors += 1

    def report(self) -> dict:
        return {'scope': 'worker_runtime_test_schema', 'ready': self.ready, 'pipeline_ready': False,
                'lease_owner': self.owner,
                'model_warmup_count': self.warmup_count, 'business_handlers': sorted(self.handlers),
                'iterations': self.iterations, 'claims': self.claims, 'acks': self.acks,
                'failures': self.failures, 'lost_claims': self.lost_claims,
                'heartbeats': self.heartbeats, 'terminal_recovery_errors': self.terminal_recovery_errors,
                'timers': self.scheduler.report()}

    def close(self) -> None:
        self.ready = False
        self._closed = True
        if self._singleton is not None:
            # GET_LOCK is connection-scoped. Explicit release before returning to the pool.
            try:
                self._singleton.exec_driver_sql('SELECT RELEASE_ALL_LOCKS()')
                self._singleton.commit()
            except Exception:
                self._singleton.invalidate()
            finally:
                self._singleton.close()
                self._singleton = None
