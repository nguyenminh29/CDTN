from app.modules.analysis.intake.contracts import allowed_database
"""Deadline monitoring over durable DB state; never edits owner, priority or due_at."""
from datetime import datetime, timedelta, timezone
import hashlib
import re

from app.models import now
from app.modules.notifications.service import notify_sla
from app.modules.reviews.service import clear_sla_alerts, ensure_sla_alert
from app.modules.tickets import repository
from app.modules.tickets.audit import event
from app.platform.transactions import lock_resources
from app.shared.errors import DomainError

WARNING_MINUTES = 60


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def deadline_identity(due_at: datetime) -> str:
    return hashlib.sha256(utc(due_at).isoformat(timespec='microseconds').encode()).hexdigest()


def current_demand(ticket, pending_reopen: bool) -> bool:
    return pending_reopen or ticket['ticket_status'] not in ('RESOLVED', 'CLOSED')


def valid_deadline(ticket) -> bool:
    return ticket['due_at'] is not None and utc(ticket['due_at']) >= utc(ticket['created_at'])


def severity(ticket, pending_reopen: bool, at: datetime, warning_minutes: int = WARNING_MINUTES):
    if not current_demand(ticket, pending_reopen) or not valid_deadline(ticket) or utc(ticket['created_at']) > utc(at):
        return None
    left = utc(ticket['due_at']) - utc(at)
    if left <= timedelta(0):
        return 'BREACHED'
    return 'WARNING' if left <= timedelta(minutes=warning_minutes) else None


class SlaService:
    def __init__(self, engine, *, clock=now, warning_minutes=WARNING_MINUTES):
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)
                or type(warning_minutes) is not int or not 1 <= warning_minutes <= 10080):
            raise DomainError(503, 'SLA_TEST_DATABASE_REQUIRED')
        self.engine, self.clock, self.warning_minutes = engine, clock, warning_minutes

    def recover(self, key, *, guard=None):
        with self.engine.begin() as c:
            repository.sla_lock_state(c)
            if guard is not None and not guard(c):
                raise DomainError(409, 'LEASE_EXPIRED')
            return repository.sla_receipt(c, key)

    def record_failure(self, key, *, guard):
        with self.engine.begin() as c:
            repository.sla_lock_state(c)
            if not guard(c):
                raise DomainError(409, 'LEASE_EXPIRED')
            if repository.sla_failure_recorded(c, key):
                return
            event(c, None, 'SLA_SCAN_FAILED', key, after={'code': 'ATTEMPTS_EXHAUSTED',
                'recovery': 'Next durable timer scan re-reads ticket state.'}, source='WORKER')

    def scan(self, *, key: str, guard=None):
        if not key or len(key) > 64:
            raise DomainError(422, 'INVALID_SCAN_KEY')
        previous = self.recover(key, guard=guard)
        if previous is not None:
            return previous
        with self.engine.connect() as c:
            ids = repository.sla_candidate_ids(c)
        visited = changed = 0
        # Bounded short transactions; retry re-reads DB and repeats safely through
        # deadline/level dedupe, without depending on a RAM cursor.
        for offset in range(0, len(ids), 20):
            batch = ids[offset:offset + 20]
            with self.engine.begin() as c:
                version = repository.sla_lock_state(c)
                lock_resources(c, tuple(batch), tuple(repository.sla_technician_ids(c, batch)))
                if guard is not None and not guard(c):
                    raise DomainError(409, 'LEASE_EXPIRED')
                at = utc(self.clock())
                stamp = at.replace(tzinfo=None)
                batch_changed = False
                for row in repository.sla_rows(c, batch):
                    if row['owner_department_id'] not in (None, 1):
                        raise DomainError(503, 'SLA_DEPARTMENT_UNSUPPORTED')
                    visited += 1
                    level = severity(row, row['pending_reopen'], at, self.warning_minutes)
                    identity = deadline_identity(row['due_at']) if valid_deadline(row) else None
                    alert_key = f"sla-monitor:v1:{row['id']}:{identity}:{level}" if level else None
                    cleared = clear_sla_alerts(c, row, keep_key=alert_key, at=stamp,
                        action='SLA_LEVEL_ADVANCED' if level else 'SLA_MONITOR_CLEARED')
                    batch_changed |= bool(cleared)
                    if level is None:
                        continue
                    policy = repository.analysis_policy(c, row['policy_version_id']) if row['policy_version_id'] else None
                    blocked = row['owner_user_id'] is None and bool(policy and
                        policy['config_json'].get('solver', {}).get('block_sla_risk', False))
                    rid, root_event, review_changed = ensure_sla_alert(c, {**row,'warning_minutes':self.warning_minutes}, alert_key, level, identity,
                        blocker=blocked, at=stamp)
                    batch_changed |= review_changed
                    recipients = set(repository.lifecycle_supervisors(c))
                    if row['owner_user_id'] is not None:
                        recipients.add(row['owner_user_id'])
                    for uid in sorted(recipients):
                        batch_changed |= notify_sla(c, uid, row, alert_key, level, identity, root_event, rid, at)
                    if blocked and row['ticket_status'] == 'OPEN' and row['dispatch_status'] in ('READY', 'QUEUED'):
                        repository.lifecycle_update(c, row['id'], {'dispatch_status': 'REVIEW_REQUIRED'}, stamp)
                        batch_changed = True
                    changed += int(review_changed)
                if guard is not None and not guard(c):
                    raise DomainError(409, 'LEASE_EXPIRED')
                if batch_changed:
                    repository.sla_bump_state(c, version, stamp)
        with self.engine.begin() as c:
            repository.sla_lock_state(c)
            if guard is not None and not guard(c):
                raise DomainError(409, 'LEASE_EXPIRED')
            previous = repository.sla_receipt(c, key)
            if previous is not None:
                return previous
            result = dict(scan_key=key, selected=len(ids), visited=visited, alert_reviews_changed=changed,
                warning_minutes=self.warning_minutes, completed_at=utc(self.clock()).isoformat())
            event(c, None, 'SLA_SCAN_COMPLETED', key, after=result, source='WORKER')
            return result
