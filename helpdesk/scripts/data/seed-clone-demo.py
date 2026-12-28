"""Create synthetic tickets only within a newly owned installer MySQL process.

This module deliberately has no standalone database-writing CLI.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import importlib.util
import json
from functools import lru_cache
from pathlib import Path
import re
import sys


DATASET = Path(__file__).resolve().parents[2] / "datasets/demo-5173-v1"
VERSION = "demo-5173-v1"
BUSINESS_TABLES = (
    "tickets", "ticket_assignments", "nlp_analyses", "ticket_intake_inputs",
    "intake_assessments", "review_cases", "ticket_comments", "notifications", "assignment_runs",
)


class DemoSeedError(RuntimeError):
    """Messages are stable public codes, never driver or credential details."""


def physical(path: Path) -> None:
    for item in (path, *path.parents):
        if item.exists() and (item.is_symlink() or item.is_junction()):
            raise DemoSeedError("DEMO_REPARSE_POINT_REFUSED")


def load_dataset(folder: Path = DATASET) -> list[dict]:
    from app.schemas.contracts import CreateTicket

    try:
        raw = (folder / "tickets.json").read_bytes()
        manifest = json.loads((folder / "manifest.json").read_bytes())
        expected_keys = {"version", "synthetic", "data_file", "ticket_count", "sha256"}
        if (set(manifest) != expected_keys or manifest["version"] != VERSION
                or manifest["synthetic"] is not True or manifest["ticket_count"] != 10
                or manifest["data_file"] != "tickets.json"
                or hashlib.sha256(raw).hexdigest() != manifest["sha256"]):
            raise DemoSeedError("DEMO_DATASET_MANIFEST_MISMATCH")
        document = json.loads(raw)
        if (set(document) != {"version", "synthetic", "tickets"}
                or document["version"] != VERSION or document["synthetic"] is not True
                or len(document["tickets"]) != 10):
            raise DemoSeedError("DEMO_DATASET_INVALID")
        result = []
        for index, item in enumerate(document["tickets"], 1):
            if (set(item) != {"id", "purpose", "payload"} or item["id"] != f"DEMO-{index:02}"
                    or not item["payload"]["title"].startswith(f"[DEMO {index:02}] ")):
                raise DemoSeedError("DEMO_DATASET_INVALID")
            payload = CreateTicket.model_validate(item["payload"])
            result.append({"id": item["id"], "purpose": item["purpose"], "payload": payload})
        if Counter(x["purpose"] for x in result) != {"incident": 6, "incomplete": 2, "inquiry": 1, "critical": 1}:
            raise DemoSeedError("DEMO_DATASET_INVALID")
        return result
    except DemoSeedError:
        raise
    except Exception:
        raise DemoSeedError("DEMO_DATASET_INVALID") from None


def validate_context(root: Path, pin: dict, process, run_dir: Path) -> None:
    physical(root)
    physical(run_dir)
    root = root.resolve()
    if (not re.fullmatch(r"[a-f0-9]{32}", run_dir.name)
            or run_dir.parent.resolve() != root / ".local/clone-setup" or not run_dir.is_dir()):
        raise DemoSeedError("DEMO_INSTALLER_OWNERSHIP_REQUIRED")
    owner = root / ".local/clone-install-owner.json"
    physical(owner)
    try:
        if json.loads(owner.read_bytes()) != {"run": run_dir.name}:
            raise DemoSeedError("DEMO_INSTALLER_OWNERSHIP_REQUIRED")
        if (len(pin["schemas"]) != 1 or not re.fullmatch(r"helpdesk_[a-z0-9_]{1,55}", pin["schemas"][0])
                or Path(pin["datadir"]).resolve() != root / ".local/mysql-data"
                or pin["server_version"] != "8.4.13"
                or not isinstance(process.args, (list, tuple))
                or Path(process.args[0]).resolve() != Path(pin["executable"]).resolve()):
            raise DemoSeedError("DEMO_INSTALLER_IDENTITY_INVALID")
        physical(Path(pin["datadir"]))
        physical(Path(pin["executable"]))
        with Path(pin["executable"]).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != pin["executable_sha256"]:
                raise DemoSeedError("DEMO_INSTALLER_IDENTITY_INVALID")
    except DemoSeedError:
        raise
    except Exception:
        raise DemoSeedError("DEMO_INSTALLER_OWNERSHIP_REQUIRED") from None


@lru_cache(maxsize=1)
def process_inspector():
    # Reuse the launcher's creation-time-aware process-tree guard unchanged.
    name = "_clone_demo_process_inspector"
    source = Path(__file__).resolve().parents[1] / "demo_launcher.py"
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def owns_server_process(server_pid: int, *, pin: dict, process) -> bool:
    if process.poll() is not None:
        return False
    if server_pid == process.pid:
        return True
    try:
        inspector = process_inspector()
        snapshot = inspector.processes()
        owner = next((p for p in snapshot if p["ProcessId"] == process.pid), None)
        if owner is None or Path(owner.get("ExecutablePath") or "").resolve() != Path(pin["executable"]).resolve():
            return False
        members = inspector.tree(owner, snapshot)
        return process.poll() is None and any(
            p["ProcessId"] == server_pid
            and Path(p.get("ExecutablePath") or "").resolve() == Path(pin["executable"]).resolve()
            for p in members)
    except Exception:
        raise DemoSeedError("DEMO_OWNED_PROCESS_UNVERIFIED") from None


def verify_identity(connection, *, root: Path, pin: dict, process, server_uuid: str | None = None) -> str:
    if process.poll() is not None:
        raise DemoSeedError("DEMO_OWNED_MYSQL_NOT_RUNNING")
    row = connection.exec_driver_sql(
        "SELECT @@port, @@datadir, @@basedir, @@version, @@server_uuid, @@pid_file, DATABASE()"
    ).one()
    port, datadir, basedir, version, actual_uuid, pid_file, schema = row
    expected_pid = root.resolve() / ".local/mysql.pid"
    physical(expected_pid)
    try:
        valid = (port == pin["port"] and Path(datadir).resolve() == Path(pin["datadir"]).resolve()
                 and (Path(basedir) / "bin/mysqld.exe").resolve() == Path(pin["executable"]).resolve()
                 and version == pin["server_version"] and schema == pin["schemas"][0]
                 and Path(pid_file).resolve() == expected_pid
                 and owns_server_process(int(expected_pid.read_text(encoding="ascii").strip()), pin=pin, process=process)
                 and (server_uuid is None or server_uuid == actual_uuid))
    except (OSError, ValueError):
        valid = False
    if not valid:
        raise DemoSeedError("DEMO_NEW_SERVER_IDENTITY_MISMATCH")
    return actual_uuid


def write_receipt(path: Path, data: dict) -> None:
    physical(path)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)


def seed_fresh_clone(engine, settings, *, root: Path, pin: dict, process, run_dir: Path) -> dict:
    from app.core.auth import require
    from app.services.commands import execute
    from app.services.tickets import create_ticket, preliminary_hint

    rows = load_dataset()
    validate_context(root, pin, process, run_dir)
    attempt = run_dir / "demo-attempt.json"
    if attempt.exists() or (run_dir / "demo-tickets.json").exists():
        raise DemoSeedError("DEMO_ALREADY_ATTEMPTED_PRESERVED")
    with engine.connect() as connection:
        identity = verify_identity(connection, root=root, pin=pin, process=process)
        if connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() != "p4_003_intake":
            raise DemoSeedError("DEMO_SCHEMA_NOT_READY")
        active = connection.exec_driver_sql("SELECT version FROM policy_versions WHERE status='ACTIVE'").scalar_one()
        if active != "policy-intake-v1":
            raise DemoSeedError("DEMO_POLICY_NOT_READY")
        for table in BUSINESS_TABLES:
            if connection.exec_driver_sql("SELECT COUNT(*) FROM `" + table + "`").scalar_one() != 0:
                raise DemoSeedError("DEMO_EXISTING_BUSINESS_DATA_PRESERVED")
    write_receipt(attempt, {"status": "STARTED", "version": VERSION, "run": run_dir.name})
    created = []
    try:
        def authorize(connection, principal):
            verify_identity(connection, root=root, pin=pin, process=process, server_uuid=identity)
            require(principal, "ticket.create")

        for item in rows:
            payload = item["payload"]
            hint = preliminary_hint(payload.title, payload.description)
            status, body = execute(
                engine, settings, 100, "tickets:create", VERSION + ":" + item["id"],
                payload.model_dump(mode="json"), authorize,
                lambda c, p, _, payload=payload, hint=hint, case=item["id"]:
                    create_ticket(c, p, payload, VERSION + ":" + case, hint),
            )
            if status != 201:
                raise DemoSeedError("DEMO_TICKET_CREATE_FAILED")
            created.append({"case": item["id"], "ticket_id": body["id"], "job_id": body["job_id"]})
        result = {"status": "CREATED", "version": VERSION, "ticket_count": len(created), "tickets": created}
        write_receipt(run_dir / "demo-tickets.json", result)
        return result
    except Exception:
        write_receipt(run_dir / "demo-failed.json", {"status": "FAILED_PRESERVED", "created_ticket_count": len(created)})
        raise DemoSeedError("DEMO_SEED_INCOMPLETE_PRESERVED") from None


if __name__ == "__main__":
    raise SystemExit("Use setup-clone.ps1 -Action configure -InitializeNewInstance -WithDemoTickets; no standalone seed is allowed.")
