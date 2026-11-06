"""Read-only preflight for P4/P5. Never runs pilot code or mutates a database.

Writes a new evidence directory; refuses to overwrite earlier observations.
No credential values, raw driver errors or ticket content are saved.
"""
import argparse
import asyncio
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings
from app.core.database import Database
from app.main import create_app

sys.stdout.reconfigure(encoding="utf-8")
EXCLUDES = [".git", ".venv", "venv", "node_modules", ".runtime", "model", "models",
            "__pycache__", ".pytest_cache", ".local", "dist"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files_at(root):
    if not root.exists():
        return {"root": str(root), "status": "MISSING", "files": []}
    command = ["rg", "--files", "--hidden", str(root)]
    for name in EXCLUDES:
        command.extend(["-g", f"!**/{name}/**"])
    try:
        completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25)
    except subprocess.TimeoutExpired:
        return {"root": str(root), "status": "TIMEOUT", "files": []}
    return {"root": str(root), "status": "OK" if completed.returncode == 0 else
            "EMPTY" if completed.returncode == 1 and not completed.stderr else "INCOMPLETE",
            "rg_exit_code": completed.returncode,
            "stderr_present": bool(completed.stderr.strip()),
            "files": completed.stdout.splitlines()}


async def api_check():
    app = create_app()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://audit") as client:
            results = {}
            for path in ["/health/live", "/health/ready", "/api/v1/tickets", "/api/v1/auth/token"]:
                response = await client.get(path)
                results[path] = {"http_status": response.status_code,
                                 "body": response.json()}
            return {"mode": "in_process_ASGI_from_current_source_not_running_server",
                    "openapi_paths": sorted(app.openapi()["paths"]), "responses": results}


def db_check():
    database = Database(Settings().db_config_path)
    try:
        if database.engine is None:
            return {"status": "UNCONFIGURED", "database_writes": False}
        with database.engine.connect() as connection:
            # Explicit read-only transaction; even an accidental DML cannot persist.
            connection.exec_driver_sql("START TRANSACTION READ ONLY")
            metadata = dict(connection.execute(text(
                "SELECT @@version AS server_version, @@port AS port, DATABASE() AS db, "
                "CURRENT_USER() AS account, @@session.time_zone AS session_timezone, "
                "@@transaction_isolation AS transaction_isolation, @@datadir AS datadir"
            )).mappings().one())
            datadir = metadata.pop("datadir")
            metadata["datadir_matches_project"] = Path(datadir).resolve() == (ROOT / ".local/mysql-data").resolve()
            tables = [dict(row) for row in connection.execute(text(
                "SELECT TABLE_NAME AS name, TABLE_TYPE AS type, ENGINE AS engine, TABLE_COLLATION AS collation "
                "FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME"
            )).mappings()]
            constraints = [dict(row) for row in connection.execute(text(
                "SELECT TABLE_NAME AS table_name, CONSTRAINT_NAME AS name, CONSTRAINT_TYPE AS type "
                "FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() "
                "ORDER BY TABLE_NAME, CONSTRAINT_NAME"
            )).mappings()]
            indexes = [dict(row) for row in connection.execute(text(
                "SELECT TABLE_NAME AS table_name, INDEX_NAME AS name, NON_UNIQUE AS non_unique, "
                "COLUMN_NAME AS column_name FROM information_schema.STATISTICS "
                "WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX"
            )).mappings()]
            connection.rollback()
        return {"status": "CONNECTED", "metadata": metadata, "tables": tables,
                "constraints": constraints, "indexes": indexes, "database_writes": False,
                "transaction": "READ ONLY; ROLLBACK", "legacy_database": "NOT_AUDITED_NO_CONNECTION"}
    except Exception as exc:
        # Do not expose connection/driver text or incorrectly claim an empty DB.
        return {"status": "UNAVAILABLE", "error_type": type(exc).__name__, "database_writes": False,
                "tables": None, "legacy_database": "NOT_AUDITED_NO_CONNECTION"}
    finally:
        database.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="New directory within helpdesk/evidence")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    output.relative_to((ROOT / "evidence").resolve())
    output.mkdir(parents=True, exist_ok=False)

    references = {str(p.relative_to(WORKSPACE)): digest(p)
                  for base in [WORKSPACE / "research", WORKSPACE / "sources"]
                  for p in base.rglob("*") if p.is_file()}
    (output / "reference-hashes-before.json").write_text(
        json.dumps(references, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("Auditing application files", flush=True)
    local = files_at(ROOT)
    application_files = []
    for name in local["files"]:
        path = Path(name)
        relative = path.relative_to(ROOT).as_posix()
        if relative.startswith(("backend/", "frontend/", "tests/", "scripts/")):
            application_files.append({"path": relative, "sha256": digest(path)})
    required = ["docs/implementation/contracts.md", "configs", "datasets", "backend/app/schemas",
                "backend/app/models", "backend/migrations", "backend/alembic.ini", "alembic.ini",
                "backend/app/nlp", "backend/app/assignment", "backend/app/services", "backend/app/api",
                "backend/app/worker"]
    presence = {name: (ROOT / name).exists() for name in required}

    searches = []
    roots = [WORKSPACE, Path("D:/cđtn"), Path("C:/Users/AD/source/repos"),
             Path("C:/Users/AD/Documents/Codex"), Path("C:/Users/AD/.codex/worktrees")]
    marker = re.compile(r"(contract|policy|snapshot|assignment|10_Ke_|START_HERE|P[345][-_]|alembic\.ini)", re.I)
    for root in roots:
        print(f"Searching selected source location: {root}", flush=True)
        search = files_at(root)
        all_files = search.pop("files")
        search["total_files_seen"] = len(all_files)
        search["matching_paths"] = [p for p in all_files if marker.search(p)]
        searches.append(search)

    plan = (WORKSPACE / "research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md").read_text(encoding="utf-8")
    tasks = {}
    for line in plan.splitlines():
        match = re.match(r"\| (P[0-9]+-[0-9]+) \|", line)
        if match:
            tasks[match[1]] = line.rsplit("|", 2)[1].strip()
    evidence_dirs = sorted(str(p.relative_to(ROOT / "evidence"))
                           for p in (ROOT / "evidence").glob("*/*") if p.is_dir() and p != output)
    print("Reading database metadata", flush=True)
    database_result = db_check()
    print(f"Database status: {database_result['status']}; inspecting API source", flush=True)
    result = {"evidence_id": "P4-P5-PREFLIGHT-20261105-v1",
              "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "app_root": str(ROOT), "physical_app_root": str(ROOT.resolve()),
              "git_present": (ROOT / ".git").exists(), "application_files": application_files,
              "prerequisite_path_presence": presence, "previous_evidence_directories": evidence_dirs,
              "plan_task_states_before_audit": tasks, "selected_source_searches": searches,
              "database": database_result, "api": asyncio.run(api_check()),
              "scope": "Selected local locations only; no full-disk/cloud/archive/credential-store search",
              "limits": ["Pilot and lab artifacts do not satisfy P3 application acceptance",
                         "No inference, solver, migration, seed or worker launched by this audit",
                         "DB unavailable does not mean DB empty"]}
    (output / "readiness-audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "database": result["database"],
                      "prerequisite_path_presence": presence,
                      "openapi_paths": result["api"]["openapi_paths"],
                      "previous_evidence_directories": evidence_dirs}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
