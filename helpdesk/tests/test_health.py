"""Scaffold checks: truthful health, restricted CORS, no credential leakage."""
import asyncio
import json

import httpx
import pytest

from app.core.config import APP_ROOT, Settings
from app.main import create_app


def request(app, path, **kwargs):
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                return await client.get(path, **kwargs)
    return asyncio.run(run())


@pytest.mark.parametrize("configuration,expected", [(None, "unconfigured"), ("{invalid", "unconfigured"),
    (json.dumps({"host": "127.0.0.1", "port": 1, "user": "probe_user",
                 "password": "do-not-expose-this", "database": "probe_database"}), "down")])
def test_unavailable_database_does_not_break_liveness(tmp_path, configuration, expected):
    config = tmp_path / "db.json"
    if configuration is not None:
        config.write_text(configuration, encoding="utf-8")
    app = create_app(Settings(_env_file=None, db_config_file=config))
    assert request(app, "/health/live").status_code == 200
    response = request(app, "/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["components"]["database"] == expected
    assert body["components"]["worker"] == body["components"]["model"] == body["components"]["policy"] == "not_implemented"
    assert body["scope"] == "api_database"
    assert all(value not in response.text for value in ["probe_user", "do-not-expose-this", "probe_database", str(config)])


def test_cors_only_allows_configured_origin(tmp_path):
    app = create_app(Settings(_env_file=None, db_config_file=tmp_path / "missing.json"))
    allowed = request(app, "/health/live", headers={"Origin": "http://127.0.0.1:5173"})
    denied = request(app, "/health/live", headers={"Origin": "https://unconfigured.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    assert "access-control-allow-origin" not in denied.headers


@pytest.mark.parametrize("origin", ["*", "https://example.com/path"])
def test_cors_rejects_non_origin_values(origin):
    with pytest.raises(ValueError):
        Settings(_env_file=None, cors_origins=[origin])


def test_config_path_is_relative_to_app_not_shell(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = Settings(_env_file=None, db_config_file=".local/db.json")
    assert settings.db_config_path == APP_ROOT / ".local/db.json"
