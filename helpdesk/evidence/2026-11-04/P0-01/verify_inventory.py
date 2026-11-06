"""Verify this inventory handoff; this is not application acceptance testing."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parents[3]
PLAN = PROJECT / "research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md"
INVENTORY = PROJECT / "helpdesk/docs/implementation/inventory.md"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


before = load(OUT / "reference-hashes-before.json")
allowed_changed = {str(PLAN)}
changed = [r["path"] for r in before if not Path(r["path"]).is_file() or digest(Path(r["path"])) != r["sha256"]]
pilot_before = load(OUT / "pilot-hashes-before.json")
pilot_changed = [r["path"] for r in pilot_before if not Path(r["path"]).is_file() or digest(Path(r["path"])) != r["sha256"]]
reference_before_paths = {r["path"] for r in before}
reference_now_paths = {str(p) for base in (PROJECT / "research", PROJECT / "sources") for p in base.rglob("*") if p.is_file()}
plan_text = PLAN.read_text(encoding="utf-8")
task_rows = re.findall(r"^\| (P\d{1,2}-\d{2}) \|.*\| (NOT_STARTED|IN_PROGRESS|BLOCKED|DONE) \|$", plan_text, re.M)
done = [task for task, state in task_rows if state == "DONE"]
missing_links = []
checked_links = 0
for document in (PLAN, INVENTORY):
    for target in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
        if "://" in target or target.startswith("#"):
            continue
        path = (document.parent / target.split("#")[0]).resolve()
        checked_links += 1
        # This output is written after all other checks and intentionally has no self-hash.
        if path == OUT / "verification.json":
            continue
        if not path.exists():
            missing_links.append({"document": str(document), "target": target})

audit = load(OUT / "artifact-audit.json")
host = load(OUT / "host-observation.json")
fs = load(OUT / "filesystem-observation.json")
checks = {
    "only_plan_changed_among_original_references": set(changed) == allowed_changed,
    "no_reference_added_or_removed": reference_before_paths == reference_now_paths,
    "pilot_artifacts_unchanged": not pilot_changed,
    "sources_remains_empty": not any((PROJECT / "sources").rglob("*")),
    "core_backlog_still_51": len(task_rows) == 51,
    "only_P0_01_done": done == ["P0-01"],
    "dashboard_count_matches": "1/51 — P0-01" in plan_text,
    "next_task_P0_02_recorded": "P0-02 — Môi trường riêng" in plan_text,
    "all_new_local_links_resolve": not missing_links,
    "local_model_files_match_historical_manifest": all(r.get("matches_manifest") for r in audit["model"]["local_files_checked"]),
    "lab_files_match_historical_manifest": all(r["matches_manifest"] for r in audit["lab_manifest_checks"]),
    "pilot_scripts_match_historical_manifest": all(r["matches_manifest"] for r in audit["pilot_script_manifest_checks"]),
    "mysql_service_observation_recorded": host["service"]["value"][0]["Status"] == "Running",
    "schema_access_limit_recorded": host["mysql_schema_directories"]["status"] == "UNAVAILABLE",
    "sql_audit_explicitly_not_run": fs["mysql_logical_schema_audit"].startswith("NOT_RUN:"),
    "historical_test_consumed_recorded": "consumed" in audit["pilot_data"]["manifest_test_status"],
    "baseline_mysql84_and_node24_preserved": "MySQL 8.4" in plan_text and "Node 24 LTS" in plan_text,
}
outputs = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "verification.json") + [PLAN, INVENTORY]
result = {
    "checked_at": datetime.now(timezone(timedelta(hours=7))).isoformat(),
    "evidence_id": "INV-20261104-v1",
    "scope": "P0-01 inventory artifact verification only; not environment, schema or application acceptance",
    "passed": all(checks.values()),
    "checks": checks,
    "original_reference_file_count": len(before),
    "changed_original_reference_paths": changed,
    "pilot_original_file_count": len(pilot_before),
    "changed_pilot_paths": pilot_changed,
    "checked_local_link_count": checked_links,
    "missing_links": missing_links,
    "core_task_count": len(task_rows),
    "done_task_ids": done,
    "files": [{"path": str(p.relative_to(PROJECT)), "bytes": p.stat().st_size, "sha256": digest(p)} for p in outputs],
}
(OUT / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"passed": result["passed"], "checks": checks, "missing_links": missing_links}, ensure_ascii=False))
raise SystemExit(0 if result["passed"] else 1)
