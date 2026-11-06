"""Verify this P0-03 delivery snapshot, without re-running historical P0-02 scripts."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent
APP = EVIDENCE.parents[2]
WORKSPACE = APP.parent
PLAN = WORKSPACE / "research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


before = read_json(EVIDENCE / "hashes-before.json")
changed = [row["path"] for row in before if sha(WORKSPACE / row["path"]) != row["sha256"]]
assert changed == [PLAN.relative_to(WORKSPACE).as_posix()], changed
# Also check the reused pilot assets against the pre-existing inventory manifest.
pilot = read_json(APP / "evidence/2026-11-04/P0-01/pilot-hashes-before.json")
assert all(sha(Path(row["path"])) == row["sha256"].lower() for row in pilot)
integration = read_json(EVIDENCE / "integration-results.json")
assert integration["status"] == "PASS" and integration["mysql"]["tables_before"] == integration["mysql"]["tables_after"] == []
assert integration["database_writes"] is False
assert "7 passed" in (EVIDENCE / "pytest.log").read_text(encoding="utf-8-sig")
build = (EVIDENCE / "frontend-build.log").read_text(encoding="utf-8-sig")
assert "built in" in build and "Build failed" not in build
assert (APP / "frontend/dist/index.html").is_file()
assert (EVIDENCE / "ui-unavailable.jpg").read_bytes().startswith(b"\xff\xd8\xff")
assert (EVIDENCE / "browser-check.md").read_text(encoding="utf-8").count("PASS") == 3

package = read_json(APP / "frontend/package.json")
lock = read_json(APP / "frontend/package-lock.json")
for key in ["dependencies", "devDependencies", "engines"]:
    assert package[key] == lock["packages"][""][key]
for name, version in (package["dependencies"] | package["devDependencies"]).items():
    assert lock["packages"][f"node_modules/{name}"]["version"] == version

plan = PLAN.read_text(encoding="utf-8")
task_rows = [line for line in plan.splitlines() if re.match(r"^\| P\d+-\d+ \|", line)]
done_rows = [line for line in task_rows if line.split("|")[-2].strip().startswith("DONE")]
assert len(task_rows) == 51 and len(done_rows) == 3
assert any(line.startswith("| P0-03 |") for line in done_rows)
assert any(line.startswith("| P0-04 |") and "NOT_STARTED" in line for line in task_rows)
assert not (APP / "backend/migrations").exists() and not (APP / "backend/app/worker").exists()

documents = [PLAN, APP / "docs/runbook.md", APP / "docs/implementation/environment.md", EVIDENCE / "browser-check.md"]
missing_links = []
for document in documents:
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
        if "://" in target or target.startswith("#"):
            continue
        path = (document.parent / target.split("#")[0]).resolve()
        if path == EVIDENCE / "verification.json":
            continue  # Created only after checks below pass.
        if not path.exists():
            missing_links.append({"document": document.name, "target": target})
assert not missing_links, missing_links

maintained = [PLAN, APP / ".gitignore", APP / ".env.example", APP / "pytest.ini", APP / "environment.txt"]
for directory, patterns in [
    (APP / "backend", ["*.py", "requirements*"]),
    (APP / "tests", ["*.py"]), (APP / "scripts", ["*.py", "*.ps1"]),
    (APP / "docs", ["*.md"]), (APP / "frontend/src", ["*.ts", "*.tsx", "*.css"]),
    (APP / "frontend/scripts", ["*.mjs"]),
]:
    for pattern in patterns:
        maintained += list(directory.rglob(pattern))
maintained += [APP / "frontend" / filename for filename in ["package.json", "package-lock.json", "tsconfig.json", "vite.config.mjs", "index.html", ".node-version"]]
maintained += [p for p in EVIDENCE.iterdir() if p.is_file() and p.name not in {"verification.json", "artifact-manifest.json"}]
maintained = sorted(set(path for path in maintained if path.is_file()))
passwords = [read_json(APP / ".local" / name)["password"].encode() for name in ["db.json", "db-admin.json"]]
leaks = [str(path.relative_to(WORKSPACE)) for path in maintained if any(value in path.read_bytes() for value in passwords)]
assert not leaks, leaks
ignore = (APP / ".gitignore").read_text()
assert all(pattern in ignore for pattern in [".local/", ".runtime/", ".venv/", "**/node_modules/", "**/dist/", "!.env.example"])
assert "VITE_" in (APP / ".env.example").read_text()
manifest = [{"path": path.relative_to(WORKSPACE).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in maintained]
(EVIDENCE / "artifact-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
result = dict(
    status="PASS", evidence_id="SCAFFOLD-20261105-v1", timestamp_utc=datetime.now(timezone.utc).isoformat(),
    checks={"api_tests": "7 passed", "http_mysql_proxy": "PASS", "browser_success_error_retry": "PASS",
            "typescript_vite_build": "PASS", "dependency_locks_unchanged": "PASS", "secret_scan": "PASS", "local_links": "PASS"},
    baseline_hashes_checked=len(before), baseline_changes=changed,
    pilot_files_unchanged=len(pilot), sources_files_changed=0, prior_P0_02_evidence_unchanged=True,
    core_tasks_done=len(done_rows), core_task_count=len(task_rows), artifact_count=len(manifest),
    artifact_manifest="artifact-manifest.json", next_task="P0-04", git_commit=None,
    limits=["API/DB scaffold readiness only", "Legacy DB unaudited", "No business schema/auth/worker/pipeline acceptance", "G0 not reached"],
)
(EVIDENCE / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
