"""Offline demo-loader and fresh-install guards; no database or model starts."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch
import uuid

import pytest


SPEC = importlib.util.spec_from_file_location("demo_setup_tests", Path(__file__).with_name("setup_clone.py"))
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)
demo = setup.load_demo_module(setup.APP_ROOT)


def copied_dataset(tmp_path):
    folder = tmp_path / "dataset"
    folder.mkdir()
    for name in ("tickets.json", "manifest.json"):
        (folder / name).write_bytes((demo.DATASET / name).read_bytes())
    return folder


def update_manifest(folder):
    value = json.loads((folder / "manifest.json").read_bytes())
    value["sha256"] = hashlib.sha256((folder / "tickets.json").read_bytes()).hexdigest()
    (folder / "manifest.json").write_text(json.dumps(value), encoding="utf-8")


def test_public_demo_has_ten_valid_distinct_payloads_and_no_credentials():
    rows = demo.load_dataset()
    assert len(rows) == 10 and len({r["id"] for r in rows}) == 10
    assert sum(r["payload"].intake_answers is not None for r in rows) == 8
    assert rows[-1]["payload"].impact == rows[-1]["payload"].urgency == "HIGH"
    text = (demo.DATASET / "tickets.json").read_text(encoding="utf-8")
    assert not any('"' + key + '"' in text for key in ("password", "jwt_secret", "access_token", "password_hash"))


def test_modified_bytes_fail_checksum_before_creating_tickets(tmp_path):
    folder = copied_dataset(tmp_path)
    with (folder / "tickets.json").open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(demo.DemoSeedError, match="DEMO_DATASET_MANIFEST_MISMATCH"):
        demo.load_dataset(folder)


@pytest.mark.parametrize("mutation", ["duplicate_id", "wrong_count", "credential", "unknown_payload", "wrong_mix"])
def test_invalid_rehashed_payloads_are_rejected(tmp_path, mutation):
    folder = copied_dataset(tmp_path)
    data = json.loads((folder / "tickets.json").read_bytes())
    if mutation == "duplicate_id": data["tickets"][1]["id"] = "DEMO-01"
    if mutation == "wrong_count": data["tickets"].pop()
    if mutation == "credential": data["tickets"][0]["password"] = "not-a-real-secret"
    if mutation == "unknown_payload": data["tickets"][0]["payload"]["force_assign"] = True
    if mutation == "wrong_mix": data["tickets"][0]["purpose"] = "critical"
    (folder / "tickets.json").write_text(json.dumps(data), encoding="utf-8")
    update_manifest(folder)
    with pytest.raises(demo.DemoSeedError, match="DEMO_DATASET_INVALID"):
        demo.load_dataset(folder)


@pytest.mark.parametrize("argv", [
    ["--action", "plan", "--with-demo-tickets"],
    ["--action", "tools", "--with-demo-tickets", "--initialize-new-instance"],
    ["--action", "configure", "--with-demo-tickets"],
])
def test_demo_cli_requires_explicit_new_configure_without_running_setup(argv):
    with patch.object(setup, "load_pin") as load, patch.object(setup, "configure") as configure, redirect_stdout(io.StringIO()) as output:
        assert setup.main(argv) == 1
    load.assert_not_called()
    configure.assert_not_called()
    assert "DEMO_REQUIRES_EXPLICIT_FRESH_CONFIGURE" in output.getvalue()


def test_existing_instance_is_preserved_even_with_demo_option(tmp_path):
    (tmp_path / ".env").write_bytes(b"existing-config")
    with patch.object(setup, "assert_ports_clear") as ports:
        with pytest.raises(setup.SetupError, match="EXISTING_INSTANCE_PRESERVED"):
            setup.configure(tmp_path, {}, b"", {}, with_demo_tickets=True)
    ports.assert_not_called()
    assert (tmp_path / ".env").read_bytes() == b"existing-config"


def test_no_owner_marker_prevents_any_database_connection(tmp_path):
    run = tmp_path / ".local/clone-setup" / uuid.uuid4().hex
    run.mkdir(parents=True)
    engine = Mock()
    with pytest.raises(demo.DemoSeedError, match="DEMO_INSTALLER_OWNERSHIP_REQUIRED"):
        demo.seed_fresh_clone(engine, Mock(), root=tmp_path, pin={}, process=Mock(), run_dir=run)
    engine.connect.assert_not_called()
    assert not (run / "demo-attempt.json").exists()


@pytest.fixture
def identity(tmp_path):
    root = tmp_path
    local = root / ".local"
    local.mkdir()
    (local / "mysql.pid").write_text("123", encoding="ascii")
    binary = root / "runtime/bin/mysqld.exe"
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b"fake-unit-binary")
    pin = {"port": 54321, "datadir": str(local / "mysql-data"), "executable": str(binary),
           "executable_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
           "schemas": ["helpdesk_unit_demo"], "server_version": "8.4.13"}
    process = SimpleNamespace(pid=123, args=[str(binary)], poll=lambda: None)
    row = (54321, pin["datadir"], str(binary.parent.parent), "8.4.13", "unit-server-uuid",
           str(local / "mysql.pid"), pin["schemas"][0])
    return root, pin, process, row


@pytest.mark.parametrize("field,new_value", [(0, 3307), (1, "D:/some-other-data"), (4, "other-uuid"), (6, "helpdesk_dev")])
def test_server_identity_drift_is_refused(identity, field, new_value):
    root, pin, process, original = identity
    row = list(original); row[field] = new_value
    connection = Mock(); connection.exec_driver_sql.return_value.one.return_value = row
    with pytest.raises(demo.DemoSeedError, match="DEMO_NEW_SERVER_IDENTITY_MISMATCH"):
        demo.verify_identity(connection, root=root, pin=pin, process=process, server_uuid=original[4])


def test_process_exit_refuses_connection_before_query(identity):
    root, pin, process, _ = identity
    process.poll = lambda: 1
    connection = Mock()
    with pytest.raises(demo.DemoSeedError, match="DEMO_OWNED_MYSQL_NOT_RUNNING"):
        demo.verify_identity(connection, root=root, pin=pin, process=process)
    connection.exec_driver_sql.assert_not_called()


def test_mysql_monitor_child_must_be_in_the_verified_owned_tree(identity):
    _, pin, process, _ = identity
    inspector = demo.process_inspector()
    owner = {"ProcessId": 123, "ParentProcessId": 1, "CreationDate": "1000",
             "ExecutablePath": pin["executable"], "CommandLine": "owned-mysql"}
    child = dict(owner, ProcessId=456, ParentProcessId=123, CreationDate="1100")
    unrelated = dict(child, ProcessId=789, ParentProcessId=999)
    old_child = dict(child, ProcessId=888, CreationDate="500")
    with patch.object(inspector, "processes", return_value=[owner, child, unrelated, old_child]):
        assert demo.owns_server_process(456, pin=pin, process=process)
        assert not demo.owns_server_process(789, pin=pin, process=process)
        assert not demo.owns_server_process(888, pin=pin, process=process)


def test_demo_failure_shuts_down_new_mysql_gracefully(tmp_path):
    pin, raw = setup.load_pin(setup.APP_ROOT)
    process = Mock()
    process.poll.return_value = None
    connection = Mock()
    cursor = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    connection.cursor.return_value.__enter__ = Mock(return_value=cursor)
    connection.cursor.return_value.__exit__ = Mock(return_value=False)
    cursor.execute.side_effect = lambda statement: setattr(process.poll, "return_value", 0) if statement == "SHUTDOWN" else None
    module = Mock()
    with patch.object(setup, "verify_tools"), patch.object(setup, "verify_python_packages"), \
            patch.object(setup, "assert_ports_clear"), patch.object(setup, "load_demo_module", return_value=module), \
            patch.object(setup, "verify_server"), patch.object(setup, "connect_admin", return_value=connection), \
            patch.object(setup, "initialize_schema", side_effect=setup.SetupError("DEMO_SEED_INCOMPLETE_PRESERVED")), \
            patch.object(setup.subprocess, "run"), patch.object(setup.subprocess, "Popen", return_value=process), \
            patch("app.nlp.encoder.verify_cache"):
        (tmp_path / "frontend/node_modules/vite").mkdir(parents=True)
        (tmp_path / "frontend/node_modules/vite/package.json").write_text("{}")
        with pytest.raises(setup.SetupError, match="DEMO_SEED_INCOMPLETE_PRESERVED"):
            setup.configure(tmp_path, pin, raw, {}, with_demo_tickets=True)
    cursor.execute.assert_called_once_with("SHUTDOWN")
    process.terminate.assert_not_called()
    assert list((tmp_path / ".local/clone-setup").glob("*/failed.json"))


def test_receipts_cannot_overwrite_previous_attempt(tmp_path):
    receipt = tmp_path / "attempt.json"
    demo.write_receipt(receipt, {"status": "STARTED"})
    before = receipt.read_bytes()
    with pytest.raises(FileExistsError):
        demo.write_receipt(receipt, {"status": "RESET"})
    assert receipt.read_bytes() == before
