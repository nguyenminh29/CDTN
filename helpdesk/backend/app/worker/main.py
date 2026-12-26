"""Offline worker entrypoint with explicit COMPUTED-only or atomic dispatch."""
import argparse
import json
import os
from pathlib import Path
import signal
from threading import Event
from time import perf_counter, sleep

from app.worker.config import WorkerConfig, WorkerConfigurationError, make_engine, read_config
from app.worker.runner import Worker


def warmup_model(cpu_threads: int):
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ['HF_DATASETS_OFFLINE'] = '1'
    from app.nlp.encoder import LocalMiniLMEncoder
    encoder = LocalMiniLMEncoder(cpu_threads=cpu_threads)
    encoder.encode(['Khởi động bộ mã hóa hỗ trợ CNTT.'])
    return encoder


def write_status(directory: Path, value: dict) -> None:
    temporary = directory / 'status.json.tmp'
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    # A Windows observer can briefly hold the destination without FILE_SHARE_DELETE.
    # Retrying replace retains atomic JSON publication and avoids killing a worker
    # merely because its status is being read.
    for attempt in range(20):
        try:
            temporary.replace(directory / 'status.json')
            return
        except PermissionError:
            if attempt == 19:
                raise
            sleep(.01)


def runtime_report(worker: Worker, config: WorkerConfig) -> dict:
    report = worker.report()
    report['startup_warmup_count'] = worker.warmup_count
    report['model_warmup_count'] = worker.warmup_count if worker.encoder is not None else 0
    report['analysis_enabled'] = config.analysis_enabled
    report['dispatch_compute_enabled'] = config.dispatch_enabled
    report['dispatch_commit_enabled'] = config.dispatch_commit_enabled
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args(argv)
    worker = engine = config = None
    pid_file = None
    owns_pid = False
    stopped = Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: stopped.set())
    try:
        config = read_config(args.config)
        config.runtime_dir.mkdir(parents=True, exist_ok=True)
        if config.stop_file.exists():
            raise WorkerConfigurationError('WORKER_STOP_FILE_EXISTS')
        pid_file = config.runtime_dir / 'worker.pid'
        with pid_file.open('x', encoding='utf-8') as stream:
            stream.write(str(os.getpid()))
        owns_pid = True
        engine = make_engine(config)
        started = perf_counter()
        from app.modules.analysis.pipeline import AnalysisPipeline
        from app.modules.analysis.service import AnalysisService
        from app.nlp.service import NLPService
        from app.worker.handlers.analyze_ticket import AnalyzeTicket

        def warmup():
            encoder = None
            from app.worker.handlers.scan_sla import install_sla
            install_sla(worker, config)
            if config.analysis_enabled:
                encoder = warmup_model(config.cpu_threads)
                nlp = NLPService(encoder=encoder, cache_dir=config.runtime_dir / 'nlp-references')
                worker.handlers['NLP_ANALYZE'] = AnalyzeTicket(AnalysisService(engine, AnalysisPipeline(nlp)))
            if config.dispatch_enabled:
                from app.modules.dispatch.service import DispatchService
                from app.worker.handlers.dispatch_batch import DispatchBatch
                dispatch = DispatchBatch(DispatchService(engine, max_batch_size=config.max_batch_size,
                    max_commit_retries=config.dispatch_max_retries, queue_enabled=config.dispatch_commit_enabled),
                    commit_enabled=config.dispatch_commit_enabled)
                worker.handlers['DISPATCH_WAKEUP'] = dispatch

                def batch_timer():
                    worker._assert_singleton()
                    dispatch.timer(config.batch_seconds)

                worker.scheduler.callbacks['BATCH'] = batch_timer
                if config.dispatch_commit_enabled:
                    def resource_rescan():
                        worker._assert_singleton()
                        dispatch.rescan(config.resource_rescan_seconds)

                    worker.scheduler.callbacks['RESOURCE_RESCAN'] = resource_rescan
            return encoder

        worker = Worker(engine, config, warmup=warmup)
        write_status(config.runtime_dir, runtime_report(worker, config))
        worker.start()
        report = runtime_report(worker, config)
        report['startup_seconds'] = perf_counter() - started
        if worker.encoder is not None:
            report['model_revision'] = worker.encoder.lock['revision']
            report['model_files_verified'] = len(worker.encoder.lock['files'])
            report['embedding_dimension'] = worker.encoder.dimension
        write_status(config.runtime_dir, report)
        print(json.dumps({'event': 'WORKER_READY', **report}), flush=True)
        while not stopped.is_set() and not config.stop_file.exists():
            busy = worker.run_once()
            write_status(config.runtime_dir, runtime_report(worker, config))
            if config.max_iterations is not None and worker.iterations >= config.max_iterations:
                break
            if not busy:
                stopped.wait(min(config.poll_seconds, worker.scheduler.next_delay()))
        return 0
    except WorkerConfigurationError:
        print(json.dumps({'event': 'WORKER_START_FAILED', 'code': 'WORKER_CONFIG_INVALID'}), flush=True)
        return 2
    except Exception:
        print(json.dumps({'event': 'WORKER_FAILED', 'code': 'WORKER_RUNTIME_ERROR'}), flush=True)
        return 1
    finally:
        try:
            if worker is not None:
                worker.close()
                if config is not None:
                    write_status(config.runtime_dir, runtime_report(worker, config))
        finally:
            try:
                if engine is not None:
                    engine.dispose()
            finally:
                if owns_pid and pid_file is not None and pid_file.read_text(encoding='utf-8') == str(os.getpid()):
                    pid_file.unlink()


if __name__ == '__main__':
    raise SystemExit(main())
