"""Read existing artifacts without importing or rerunning the pilot experiments."""
from collections import Counter
from datetime import datetime, timezone, timedelta
from importlib import metadata
from pathlib import Path
import hashlib
import json
import os
import platform
import shutil
import sys

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parents[3]
PILOT = PROJECT / "work/feasibility-20261017"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def file_record(path):
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha256(path)}


rows = read_json(PILOT / "dataset.json")
snapshots = read_json(PILOT / "assignment_snapshots.json")
splits = sorted({row["split"] for row in rows})
groups = {s: {r["incident_group_id"] for r in rows if r["split"] == s} for s in splits}
texts = {s: {r["description"].strip() for r in rows if r["split"] == s} for s in splits}
overlap = []
for i, left in enumerate(splits):
    for right in splits[i + 1:]:
        overlap.append({"splits": [left, right], "group_overlap": len(groups[left] & groups[right]),
                        "exact_description_overlap": len(texts[left] & texts[right])})

model_manifest = read_json(PILOT / "model_manifest.json")
model_files = []
for expected in model_manifest["files"]:
    path = PILOT / "model" / expected["file"]
    record = {"file": expected["file"], "exists": path.is_file()}
    if path.is_file():
        record.update(bytes=path.stat().st_size, sha256=sha256(path))
        record["matches_manifest"] = record["bytes"] == expected["bytes"] and record["sha256"] == expected["sha256"]
    model_files.append(record)

pilot_manifest = read_json(PILOT / "experiment_manifest.json")
script_checks = []
for name, expected in pilot_manifest["scripts"].items():
    path = PILOT / name
    script_checks.append({"file": name, "exists": path.is_file(),
                          "matches_manifest": path.is_file() and sha256(path) == expected})

lab_root = PROJECT / "research/08_OR_Tools_Hoc_tu_goc_va_Lab_nho"
lab_manifest = read_json(lab_root / "MANIFEST.json")
lab_checks = []
for name, expected in lab_manifest["file_sha256"].items():
    path = lab_root / name.replace("\\", "/")
    lab_checks.append({"file": name, "exists": path.is_file(),
                       "matches_manifest": path.is_file() and sha256(path) == expected})

versions = {}
for package in ("ortools", "onnxruntime", "tokenizers", "numpy", "sentence-transformers", "torch",
                "fastapi", "uvicorn", "sqlalchemy", "alembic", "pymysql", "pytest"):
    try:
        versions[package] = metadata.version(package)
    except metadata.PackageNotFoundError:
        versions[package] = None

baseline_paths = sorted((PROJECT / "research").rglob("*")) + sorted((PROJECT / "sources").rglob("*"))
baseline_records = [file_record(p) for p in baseline_paths if p.is_file()]
baseline_file = OUT / "reference-hashes-before.json"
if not baseline_file.exists():
    baseline_file.write_text(json.dumps(baseline_records, ensure_ascii=False, indent=2), encoding="utf-8")

pilot_paths = sorted(p for p in PILOT.iterdir() if p.is_file())
pilot_records = [file_record(p) for p in pilot_paths]
pilot_baseline_file = OUT / "pilot-hashes-before.json"
if not pilot_baseline_file.exists():
    pilot_baseline_file.write_text(json.dumps(pilot_records, ensure_ascii=False, indent=2), encoding="utf-8")

docx_candidates = sorted(Path("D:/BM CĐTN").glob("*.docx"))
result = {
    "captured_at": datetime.now(timezone(timedelta(hours=7))).isoformat(),
    "method": "stdlib metadata, JSON parsing and SHA-256 only; no model inference, solve, SQL or experiment rerun",
    "runtime_for_this_audit_only": {"executable": sys.executable, "python": sys.version,
                                   "platform": platform.platform(), "logical_cpus": os.cpu_count(),
                                   "sandbox_package_metadata": versions},
    "project_disk_free_bytes": shutil.disk_usage(PROJECT).free,
    "sources_files": [r for r in baseline_records if Path(r["path"]).is_relative_to(PROJECT / "sources")],
    "application_git_directory_exists": (PROJECT / "helpdesk/.git").exists(),
    "project_git_directory_exists": (PROJECT / ".git").exists(),
    "pilot_data": {"version": pilot_manifest["dataset_version"], "samples": len(rows),
                   "split_counts": dict(Counter(r["split"] for r in rows)),
                   "categories": dict(Counter(r["category"] for r in rows)),
                   "source_counts": dict(Counter(r["source"] for r in rows)),
                   "incident_groups": len({r["incident_group_id"] for r in rows}),
                   "split_overlap": overlap, "manifest_test_status": pilot_manifest["test_status"],
                   "semantic_leakage_audited": False},
    "pilot_engine_snapshots": {"count": len(snapshots),
                               "regimes": dict(Counter(s.get("regime", "not_set") for s in snapshots)),
                               "unique_snapshot_ids": len({s["id"] for s in snapshots}),
                               "not_final_experiment_evidence": True},
    "model": {"model_id": model_manifest["model_id"], "revision": model_manifest["revision"],
              "backend": model_manifest["backend"], "local_files_checked": model_files,
              "pytorch_weight_files": [p.name for p in (PILOT / "model").glob("*")
                                       if p.suffix in (".bin", ".safetensors")],
              "license_revalidation_pending": True},
    "pilot_script_manifest_checks": script_checks,
    "lab_manifest_checks": lab_checks,
    "reference_files_hashed": len(baseline_records),
    "pilot_files_hashed": len(pilot_records),
    "docx_candidates_metadata_only": [file_record(p) for p in docx_candidates],
    "external_research_copy_comparison": [
        {"file": p.name, "external_exists": (Path("D:/cđtn") / p.name).is_file(),
         "same_sha256": (Path("D:/cđtn") / p.name).is_file() and sha256(p) == sha256(Path("D:/cđtn") / p.name)}
        for p in sorted((PROJECT / "research").glob("*.md"))
    ],
}
(OUT / "artifact-audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"samples": len(rows), "split_counts": result["pilot_data"]["split_counts"],
                  "snapshots": len(snapshots), "model_files_match": all(r.get("matches_manifest") for r in model_files),
                  "pilot_scripts_match": all(r["matches_manifest"] for r in script_checks),
                  "lab_files_match": all(r["matches_manifest"] for r in lab_checks),
                  "packages": versions, "reference_hash_count": len(baseline_records)}, ensure_ascii=False))
