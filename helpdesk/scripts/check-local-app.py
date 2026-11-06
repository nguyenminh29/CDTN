"""P0-03: verify running API/UI and inspect the project DB read-only.

Run after start-api.ps1 and npm run dev. Does not start/stop services or write DB.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings
from app.core.database import Database


def main():
    evidence = ROOT / "evidence/2026-11-05/P0-03"
    result = {"evidence_id": "SCAFFOLD-20261105-v1", "timestamp_utc": datetime.now(timezone.utc).isoformat()}
    database = Database(Settings().db_config_path)
    try:
        assert database.engine is not None
        with database.engine.connect() as conn:
            db = dict(conn.execute(text(
                "SELECT @@version AS server_version, @@port AS port, DATABASE() AS db, "
                "CURRENT_USER() AS account, @@datadir AS datadir"
            )).mappings().one())
            assert db["server_version"].startswith("8.4.") and db["port"] == 3307
            assert db["db"] == "helpdesk_dev" and db["account"] == "helpdesk_app@127.0.0.1"
            assert Path(db.pop("datadir")).resolve() == ROOT / ".local/mysql-data"
            db["tables_before"] = [row[0] for row in conn.execute(text("SHOW TABLES"))]
        with httpx.Client(timeout=8, trust_env=False) as client:
            responses = {}
            for key, url in {
                "live": "http://127.0.0.1:8000/health/live",
                "ready": "http://127.0.0.1:8000/health/ready",
                "ui_proxy_ready": "http://127.0.0.1:5173/health/ready",
            }.items():
                response = client.get(url)
                assert response.status_code == 200, key
                responses[key] = {"url": url, "http_status": response.status_code, "body": response.json()}
            assert responses["ready"]["body"] == responses["ui_proxy_ready"]["body"]
            assert responses["ready"]["body"]["components"]["database"] == "up"
            assert responses["ready"]["body"]["components"]["worker"] == "not_implemented"
            ui = client.get("http://127.0.0.1:5173/")
            assert ui.status_code == 200 and '<html lang="vi">' in ui.text and "/src/main.tsx" in ui.text
            openapi = client.get("http://127.0.0.1:8000/openapi.json").json()
            assert set(openapi["paths"]) == {"/health/live", "/health/ready"}
            assert client.get("http://127.0.0.1:8000/api/v1/tickets").status_code == 404
            allowed = client.get("http://127.0.0.1:8000/health/ready", headers={"Origin": "http://127.0.0.1:5173"})
            denied = client.get("http://127.0.0.1:8000/health/ready", headers={"Origin": "https://unconfigured.example"})
            assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
            assert "access-control-allow-origin" not in denied.headers
        with database.engine.connect() as conn:
            db["tables_after"] = [row[0] for row in conn.execute(text("SHOW TABLES"))]
        assert db["tables_before"] == db["tables_after"] == []
        result.update(status="PASS", mysql=db, http=responses, ui_html="PASS", openapi_paths=list(openapi["paths"]),
                      cors="PASS", business_endpoint_absent=True, database_writes=False,
                      limits=["Readiness scope is API/DB only", "Legacy DB not audited", "No business schema/worker/model/policy acceptance"])
        (evidence / "integration-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        database.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Do not expose SQL/driver exception text with credentials.
        print(json.dumps({"status": "FAIL", "error_type": type(exc).__name__}))
        raise SystemExit(1)
