"""Opt-in tests using a newly initialized MySQL instance, never the main DB."""
import importlib.util
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import time
from unittest.mock import patch
import uuid

import pytest
from sqlalchemy import URL, create_engine

from app.platform.config import APP_ROOT, Settings


SPEC = importlib.util.spec_from_file_location("clone_demo_mysql_setup", APP_ROOT / "scripts/setup_clone.py")
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)
demo = setup.load_demo_module(APP_ROOT)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream)


@pytest.fixture(scope="module")
def isolated_server(tmp_path_factory):
    if os.environ.get("HELPDESK_CLONE_DEMO_MYSQL_TESTS") != "1":
        pytest.skip("Explicit isolated-MySQL opt-in is required")
    root = tmp_path_factory.mktemp("clone-demo-mysql").resolve()
    assert root.drive.upper() == "D:" and root.is_relative_to(APP_ROOT / ".local") and root != APP_ROOT
    local = root / ".local"
    local.mkdir()
    pin, _ = setup.load_pin(APP_ROOT)
    binary = Path(pin["executable"])
    assert setup.digest(binary) == pin["executable_sha256"]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    assert port not in {3307, 8000, 5173, 5174, 50273, 53898}
    database = "helpdesk_clone_demo_test_" + uuid.uuid4().hex[:12]
    pin = dict(pin, port=port, schemas=[database], datadir=str(local / "mysql-data"))
    base = {"host": "127.0.0.1", "port": port, "database": database}
    admin = dict(base, user="root", password=secrets.token_hex(32))
    app = dict(base, user="helpdesk_app", password=secrets.token_hex(32))
    auth = {"password": secrets.token_urlsafe(24), "jwt_secret": secrets.token_urlsafe(48)}
    documents = {".local/db.json": setup.json_bytes(app), ".local/db-admin.json": setup.json_bytes(admin),
                 ".local/demo-auth.json": setup.json_bytes(auth)}
    for rel, data in documents.items(): setup.write_new(root / rel, data)
    ini = local / "my.ini"
    text = ("[mysqld]\n" + f"basedir={binary.parent.parent.as_posix()}\n"
            + f"datadir={(local / 'mysql-data').as_posix()}\n"
            + f"log-error={(local / 'mysql-error.log').as_posix()}\n"
            + f"pid-file={(local / 'mysql.pid').as_posix()}\n"
            + f"bind-address=127.0.0.1\nport={port}\nmysqlx=OFF\nskip-name-resolve=ON\n"
            + "character-set-server=utf8mb4\ncollation-server=utf8mb4_0900_ai_ci\n"
            + "default-time-zone=+00:00\ninnodb-buffer-pool-size=64M\n")
    setup.write_new(ini, text.encode())
    bootstrap = local / "bootstrap.sql"
    setup.write_new(bootstrap, setup.bootstrap_sql(pin, documents))
    process = None
    started = False
    try:
        with (local / "initialize.log").open("xb") as output:
            subprocess.run([str(binary), "--defaults-file=" + str(ini), "--initialize-insecure"],
                stdout=output, stderr=subprocess.STDOUT, check=True, timeout=180,
                creationflags=subprocess.CREATE_NO_WINDOW)
        with (local / "startup.log").open("xb") as output:
            process = subprocess.Popen([str(binary), "--defaults-file=" + str(ini), "--init-file=" + str(bootstrap)],
                stdout=output, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        deadline = time.monotonic() + 90
        while True:
            if process.poll() is not None:
                pytest.fail("Owned test MySQL exited; inspect its private startup log", pytrace=False)
            try:
                with setup.connect_admin(documents) as connection:
                    setup.verify_server(connection, root, pin)
                break
            except Exception:
                if time.monotonic() > deadline:
                    pytest.fail("Owned test MySQL startup timed out; private logs retained", pytrace=False)
                time.sleep(0.3)
        started = True
        with setup.connect_admin(documents) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT @@port,@@datadir,@@basedir,@@version,@@server_uuid,@@pid_file,DATABASE()")
                diagnostic = list(cursor.fetchone())
        try:
            diagnostic_pid = (local / "mysql.pid").read_text(encoding="ascii").strip()
        except OSError as error:
            diagnostic_pid = type(error).__name__
        write_json(local / "test-server-identity.json", {"server": diagnostic,
            "owned_process_id": process.pid, "pid_file_read": diagnostic_pid})
        yield {"root": root, "pin": pin, "process": process, "documents": documents,
               "app": app, "auth": auth, "schemas": [database]}
    finally:
        if process is not None and process.poll() is None:
            try:
                if started:
                    with setup.connect_admin(documents) as connection:
                        setup.verify_server(connection, root, pin)
                        with connection.cursor() as cursor: cursor.execute("SHUTDOWN")
                    process.wait(timeout=45)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=30)
        write_json(local / "test-server-result.json", {"stopped": process is None or process.poll() is not None,
            "port": port, "datadir": pin["datadir"], "main_database_accessed": False})
        # Only our new private file, never an application/evidence file.
        if started and bootstrap.exists(): bootstrap.unlink()


@pytest.fixture
def target(isolated_server):
    server = isolated_server
    name = "helpdesk_clone_demo_test_" + uuid.uuid4().hex[:12]
    with setup.connect_admin(server["documents"]) as connection:
        setup.verify_server(connection, server["root"], server["pin"])
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE `" + name + "` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
            cursor.execute("GRANT ALL PRIVILEGES ON `" + name + "`.* TO 'helpdesk_app'@'127.0.0.1'")
    server["schemas"].append(name)
    config = dict(server["app"], database=name)
    documents = dict(server["documents"], **{".local/db.json": setup.json_bytes(config)})
    pin = dict(server["pin"], schemas=[name])
    run = server["root"] / ".local/clone-setup" / uuid.uuid4().hex
    run.mkdir(parents=True)
    owner = server["root"] / ".local/clone-install-owner.json"
    owner.write_text(json.dumps({"run": run.name}), encoding="utf-8")
    config_file = run / "db.json"
    write_json(config_file, config)
    settings = Settings(_env_file=None, db_config_file=config_file, jwt_secret=server["auth"]["jwt_secret"])
    engine = create_engine(URL.create("mysql+pymysql", host=config["host"], port=config["port"],
        username=config["user"], password=config["password"], database=name, query={"charset": "utf8mb4"}),
        hide_parameters=True, connect_args={"connect_timeout": 3, "read_timeout": 10, "write_timeout": 10,
                                         "init_command": "SET time_zone = '+00:00'"})
    context = {"root": server["root"], "pin": pin, "process": server["process"], "run_dir": run}
    try:
        yield {"engine": engine, "settings": settings, "documents": documents, "context": context, "run": run}
    finally:
        engine.dispose()


def counts(engine):
    with engine.connect() as connection:
        return {table: connection.exec_driver_sql("SELECT COUNT(*) FROM `" + table + "`").scalar_one()
                for table in (*demo.BUSINESS_TABLES, "worker_jobs", "ticket_events", "idempotency_records")}


def test_default_install_keeps_empty_ticket_database(target):
    assert setup.initialize_schema(APP_ROOT, target["documents"]) is None
    assert counts(target["engine"])["tickets"] == 0
    assert not (target["run"] / "demo-attempt.json").exists()


def test_integrated_demo_creates_real_tickets_jobs_and_audit_without_worker(target):
    result = setup.initialize_schema(APP_ROOT, target["documents"], demo=target["context"])
    assert result["ticket_count"] == 10
    observed = counts(target["engine"])
    assert observed["tickets"] == observed["ticket_intake_inputs"] + 2 == 10
    assert observed["ticket_assignments"] == observed["nlp_analyses"] == observed["intake_assessments"] == 0
    assert observed["review_cases"] == 1
    with target["engine"].connect() as connection:
        rows = connection.exec_driver_sql("SELECT title,ticket_status,dispatch_status,input_revision,row_version,requester_id FROM tickets ORDER BY id").all()
        assert all(r[1:] == ("OPEN", "PENDING_ANALYSIS", 1, 1, 100) for r in rows)
        assert len({r[0] for r in rows}) == 10
        assert connection.exec_driver_sql("SELECT COUNT(*) FROM worker_jobs WHERE type='NLP_ANALYZE' AND status='PENDING'").scalar_one() == 10
        assert connection.exec_driver_sql("SELECT COUNT(*) FROM ticket_events WHERE type='CREATED'").scalar_one() == 10
        assert connection.exec_driver_sql("SELECT COUNT(*) FROM notifications WHERE user_id=100 AND kind='CREATED'").scalar_one() == 10
    assert json.loads((target["run"] / "demo-tickets.json").read_text())["ticket_count"] == 10
    before = counts(target["engine"])
    with pytest.raises(demo.DemoSeedError, match="DEMO_ALREADY_ATTEMPTED_PRESERVED"):
        demo.seed_fresh_clone(target["engine"], target["settings"], **target["context"])
    assert counts(target["engine"]) == before


def test_nonempty_target_is_preserved_before_any_demo_attempt(target):
    setup.initialize_schema(APP_ROOT, target["documents"])
    from app.core.auth import require
    from app.schemas.contracts import CreateTicket
    from app.services.commands import execute
    from app.services.tickets import create_ticket, preliminary_hint
    payload = CreateTicket(title="Existing synthetic test ticket", description="Owned integration-test record", impact="LOW", urgency="LOW")
    execute(target["engine"], target["settings"], 100, "tickets:create", "preexisting-test-ticket",
        payload.model_dump(mode="json"), lambda c, p: require(p, "ticket.create"),
        lambda c, p, _: create_ticket(c, p, payload, "isolated-test", preliminary_hint(payload.title, payload.description)))
    before = counts(target["engine"])
    with pytest.raises(demo.DemoSeedError, match="DEMO_EXISTING_BUSINESS_DATA_PRESERVED"):
        demo.seed_fresh_clone(target["engine"], target["settings"], **target["context"])
    assert counts(target["engine"]) == before
    assert not (target["run"] / "demo-attempt.json").exists()


def test_wrong_server_identity_refuses_all_demo_writes(target):
    setup.initialize_schema(APP_ROOT, target["documents"])
    context = dict(target["context"], pin=dict(target["context"]["pin"], port=target["context"]["pin"]["port"] + 1))
    before = counts(target["engine"])
    with pytest.raises(demo.DemoSeedError, match="DEMO_NEW_SERVER_IDENTITY_MISMATCH"):
        demo.seed_fresh_clone(target["engine"], target["settings"], **context)
    assert counts(target["engine"]) == before


def test_partial_failure_is_preserved_and_cannot_be_replayed(target):
    setup.initialize_schema(APP_ROOT, target["documents"])
    from app.services import tickets as ticket_service
    original = ticket_service.create_ticket
    calls = 0

    def interrupted(*args, **kwargs):
        nonlocal calls
        calls += 1
        value = original(*args, **kwargs)
        if calls == 2: raise RuntimeError("synthetic interruption")
        return value

    with patch.object(ticket_service, "create_ticket", side_effect=interrupted):
        with pytest.raises(demo.DemoSeedError, match="DEMO_SEED_INCOMPLETE_PRESERVED"):
            demo.seed_fresh_clone(target["engine"], target["settings"], **target["context"])
    after = counts(target["engine"])
    assert after["tickets"] == 1  # second command rolled back ticket/event/job together
    with pytest.raises(demo.DemoSeedError, match="DEMO_ALREADY_ATTEMPTED_PRESERVED"):
        demo.seed_fresh_clone(target["engine"], target["settings"], **target["context"])
    assert counts(target["engine"]) == after
    assert json.loads((target["run"] / "demo-failed.json").read_text())["created_ticket_count"] == 1
