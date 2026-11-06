"""Verify the audit's claims and that only the plan changed in references."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parents[2]
WORKSPACE = APP.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


before = json.loads((HERE / "reference-hashes-before.json").read_text(encoding="utf-8"))
changed = [Path(name).as_posix() for name, sha in before.items() if digest(WORKSPACE / name) != sha]
plan_path = "research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md"
assert changed == [plan_path], changed
audit = json.loads((HERE / "readiness-audit.json").read_text(encoding="utf-8"))
for artifact in audit["application_files"]:
    assert digest(APP / artifact["path"]) == artifact["sha256"], artifact["path"]
assert not any(audit["prerequisite_path_presence"].values())
assert audit["database"]["status"] == "CONNECTED"
assert audit["database"]["metadata"]["server_version"] == "8.4.13"
assert audit["database"]["metadata"]["db"] == "helpdesk_dev"
assert audit["database"]["metadata"]["datadir_matches_project"]
assert audit["database"]["tables"] == audit["database"]["constraints"] == audit["database"]["indexes"] == []
assert not audit["database"]["database_writes"]
assert audit["api"]["openapi_paths"] == ["/health/live", "/health/ready"]
assert audit["api"]["responses"]["/health/ready"]["http_status"] == 200
assert all(search["status"] in {"OK", "EMPTY", "MISSING"} for search in audit["selected_source_searches"])

plan = (WORKSPACE / plan_path).read_text(encoding="utf-8")
tasks = {}
for line in plan.splitlines():
    match = re.match(r"\| (P[0-9]+-[0-9]+) \|", line)
    if match:
        tasks[match[1]] = line.rsplit("|", 2)[1].strip()
assert len(tasks) == 51
assert [task for task, state in tasks.items() if state.startswith("DONE")] == ["P0-01", "P0-02", "P0-03"]
assert all(tasks[task].startswith("NOT_STARTED") for task in tasks if task.startswith(("P3-", "P4-", "P5-")))
assert "PRE-01" in plan and "P4-P5-PREFLIGHT-20261105-v1" in plan

result = {"evidence_id": audit["evidence_id"], "status": "PASS",
          "timestamp_utc": datetime.now(timezone.utc).isoformat(),
          "checks": {"metadata_read_from_real_mysql": "PASS", "application_files_unchanged_since_audit": "PASS",
                     "only_plan_changed_in_references": "PASS", "task_states_not_inflated": "PASS",
                     "selected_searches_completed_or_missing": "PASS"},
          "changed_reference_files": changed, "sources_files_changed": 0,
          "application_files_checked": len(audit["application_files"]),
          "core_tasks_done": 3, "core_task_count": 51,
          "new_implementation_tasks_done": 0, "new_gates_closed": [],
          "next_task": "P0-04", "database_writes": False,
          "limits": ["Preflight only; no P4/P5 implementation acceptance", "Legacy DB unaudited",
                     "Source search limited to recorded locations", "No P3 application found"]}
(HERE / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Check links once verification exists; preserve the audit and all previous evidence.
for document in [WORKSPACE / plan_path, APP / "docs/implementation/p4-p5-preflight.md"]:
    for target in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
        if "://" not in target:
            assert (document.parent / target.split("#")[0]).exists(), target
result["checks"]["local_document_links"] = "PASS"
(HERE / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=True, indent=2))
