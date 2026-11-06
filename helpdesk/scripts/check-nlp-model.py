"""P2-01 evidence: fresh-process offline model benchmark + read-only DB audit.

No ticket dataset, references, policy, model comparison or final test is opened.
Output must be a new directory in evidence/; never rewrites earlier runs.
"""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

TEXTS = ["Không đăng nhập được vào VPN nội bộ.",
         "Máy in không nhận lệnh in từ máy tính.",
         "Outlook không gửi được thư.",
         "Tôi đăng nhập được, nhưng không truy cập thư mục chia sẻ.",
         "Phần mềm kế toán báo lỗi kết nối cơ sở dữ liệu."]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source_hashes():
    return {str(p.relative_to(ROOT.parent)): sha(p)
            for p in sorted((ROOT.parent / "sources").rglob("*")) if p.is_file()}


def db_observation():
    from sqlalchemy import text
    from app.core.config import Settings
    from app.core.database import Database
    database = Database(Settings().db_config_path)
    try:
        if database.engine is None:
            return {"status": "UNCONFIGURED", "tables": None}
        with database.engine.connect() as connection:
            connection.exec_driver_sql("START TRANSACTION READ ONLY")
            identity = dict(connection.execute(text(
                "SELECT @@version AS version, @@port AS port, DATABASE() AS db, "
                "CURRENT_USER() AS account, @@datadir AS datadir"
            )).mappings().one())
            identity["datadir_matches_project"] = (
                Path(identity.pop("datadir")).resolve() == (ROOT / ".local/mysql-data").resolve())
            tables = [dict(row) for row in connection.execute(text(
                "SELECT TABLE_NAME AS name, ENGINE AS engine FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME"
            )).mappings()]
            counts = dict(connection.execute(text(
                "SELECT (SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS "
                "WHERE TABLE_SCHEMA=DATABASE()) AS constraint_count, "
                "(SELECT COUNT(*) FROM information_schema.STATISTICS "
                "WHERE TABLE_SCHEMA=DATABASE()) AS index_column_count"
            )).mappings().one())
            connection.rollback()
        return {"status": "CONNECTED", "identity": identity, "tables": tables, **counts,
                "transaction": "READ ONLY; ROLLBACK", "database_writes": False}
    except Exception as exc:
        # Do not leak credentials or SQLAlchemy exception text into evidence.
        return {"status": "UNAVAILABLE", "error_type": type(exc).__name__, "tables": None}
    finally:
        database.close()


def summary(samples):
    return {"samples_seconds": samples, "median_seconds": statistics.median(samples),
            "min_seconds": min(samples), "max_seconds": max(samples)}


def child():
    # Start in a fresh process: both HF stacks explicitly offline before import.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from app.nlp.encoder import DEFAULT_CACHE, LocalMiniLMEncoder, MODEL_ID, MODEL_REVISION, TextTooLongError

    # Fail any Python socket connection, even if a library ignores offline flags.
    def forbid_network(event, args):
        if event in {"socket.connect", "socket.getaddrinfo"}:
            raise RuntimeError("Network forbidden during P2-01 inference")
    sys.addaudithook(forbid_network)
    started = perf_counter()
    encoder = LocalMiniLMEncoder()
    initialization_seconds = perf_counter() - started
    started = perf_counter()
    vectors = encoder.encode(TEXTS)
    first_batch = perf_counter() - started
    timings = {}
    for name, batch in [("warm_single", TEXTS[:1]), ("warm_batch_5", TEXTS)]:
        samples = []
        for _ in range(10):
            started = perf_counter()
            encoder.encode(batch)
            samples.append(perf_counter() - started)
        timings[name] = summary(samples)
    overflow = "VPN " * 127
    try:
        encoder.encode([overflow])
    except TextTooLongError:
        overflow_rejected = True
    else:
        overflow_rejected = False
    import numpy as np
    import torch
    # Use the Windows host's process counter, with no additional dependency.
    memory = subprocess.run([
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        f"(Get-Process -Id {os.getpid()}).WorkingSet64",
    ], capture_output=True, text=True, check=True, timeout=15)
    return {"pid": os.getpid(), "model_id": MODEL_ID, "model_revision": MODEL_REVISION,
            "source_url": encoder.lock["source_url"], "local_cache": str(DEFAULT_CACHE),
            "license": encoder.lock["license"],
            "device": str(encoder._model.device), "cpu_threads": torch.get_num_threads(),
            "interop_threads": torch.get_num_interop_threads(),
            "max_seq_length": encoder.max_seq_length, "dimension": encoder.dimension,
            "model_files_verified": len(encoder.lock["files"]),
            "model_bytes": sum(item["bytes"] for item in encoder.lock["files"]),
            "offline_env": True, "python_network_audit_guard": True,
            "timings": {**encoder.timings, "initialization_seconds": initialization_seconds,
                        "first_batch_5_seconds": first_batch, **timings},
            "texts": TEXTS, "purpose": "synthetic smoke probes only; no gold labels or quality metrics",
            "token_counts_including_specials": [encoder.token_count(text) for text in TEXTS],
            "vectors_shape": list(vectors.shape), "dtype": str(vectors.dtype),
            "all_finite": bool(np.isfinite(vectors).all()),
            "vector_norms": np.linalg.norm(vectors, axis=1).tolist(),
            "embeddings": vectors.tolist(),
            "overflow": {"tokens": encoder.token_count(overflow), "rejected": overflow_rejected},
            "process_working_set_after_bytes": int(memory.stdout.strip()),
            "memory_measurement": "Windows Get-Process.WorkingSet64 after inference; not peak",
            "package_versions": {name: version(name) for name in [
                "sentence-transformers", "transformers", "torch", "numpy"]}}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", help="New run directory within helpdesk/evidence")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        print(json.dumps(child(), ensure_ascii=False))
        return
    if not args.output:
        parser.error("--output is required")
    output = (ROOT / args.output).resolve()
    output.relative_to((ROOT / "evidence").resolve())
    output.mkdir(parents=True, exist_ok=False)
    references = source_hashes()
    (output / "sources-before.json").write_text(json.dumps(references, indent=2) + "\n", encoding="utf-8")
    before = db_observation()
    print(f"MySQL before: {before['status']}; starting fresh offline model process", flush=True)
    started = perf_counter()
    completed = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child"],
                               capture_output=True, text=True, encoding="utf-8", timeout=180)
    duration = perf_counter() - started
    (output / "model-process.stderr.log").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode:
        (output / "model-process.stdout.log").write_text(completed.stdout, encoding="utf-8")
        raise RuntimeError("Model benchmark failed; inspect child logs")
    model = json.loads(completed.stdout)
    after = db_observation()
    observed_sources_unchanged = references == source_hashes()
    application_files = {str(p.relative_to(ROOT)): sha(p)
                         for base in [ROOT / "backend/app", ROOT / "tests", ROOT / "scripts"]
                         for p in sorted(base.rglob("*"))
                         if p.is_file() and "__pycache__" not in p.parts}
    prerequisites = {name: (ROOT / name).exists() for name in [
        "docs/implementation/contracts.md", "configs", "datasets", "backend/app/worker",
        "backend/app/assignment", "backend/migrations"]}
    result = {"evidence_id": "NLP-P2-01-20261105-v1", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
              "logical_cpu_count": os.cpu_count(), "app_root": str(ROOT),
              "db_before": before, "db_after": after, "db_metadata_unchanged": before == after,
              "legacy_db": "NOT_AUDITED_NO_CONNECTION", "application_files": application_files,
              "prerequisite_presence": prerequisites, "synced_sources_unchanged": observed_sources_unchanged,
              "fresh_process_wall_seconds": duration, "model": model,
              "limits": ["Fresh Python process, OS disk cache not evicted; not a cold disk benchmark",
                         "One fresh load, ten warm calls per mode, CPU threads=4; no latency guarantee",
                         "Working set measured after inference, not peak RAM or incremental model-only memory",
                         "No dataset/test labels read; no classification accuracy or information gate validated",
                         "Only P2-01 acceptance; P2-02..04 and G0/G1 remain incomplete"]}
    (output / "model-check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not observed_sources_unchanged or before["status"] != "CONNECTED" or after["status"] != "CONNECTED":
        raise RuntimeError("Source/DB audit incomplete; inspect model-check.json")
    if before != after or not model["overflow"]["rejected"]:
        raise RuntimeError("Invariant check failed; inspect model-check.json")
    print(json.dumps({"output": str(output), "db": before, "model_timings": model["timings"],
                      "sources_unchanged": observed_sources_unchanged}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
