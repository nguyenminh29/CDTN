"""Fresh-install safety tests. No database, model or network is started."""
import importlib.util
import io
import json
from pathlib import Path
from contextlib import redirect_stdout
import sys
from unittest.mock import patch
import zipfile

import pytest


SPEC = importlib.util.spec_from_file_location("setup_clone", Path(__file__).with_name("setup_clone.py"))
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


@pytest.fixture
def release():
    return setup.load_pin(setup.APP_ROOT)


def test_public_pin_is_exact_existing_candidate_and_has_no_secret_fields(release):
    pin, raw = release
    candidate = setup.read_json(setup.APP_ROOT / "configs/intake-candidate-v1.json")
    assert setup.hashlib.sha256(raw).hexdigest() == candidate["runtime_hashes"][r".local\integration-instance.json"]
    assert set(pin) == setup.PIN_KEYS
    assert not {"password", "user", "jwt_secret", "token"}.intersection(pin)
    setup.verify_candidate_files(setup.APP_ROOT, raw)


def test_modified_pin_template_is_rejected(tmp_path):
    folder = tmp_path / "configs/install"
    folder.mkdir(parents=True)
    (folder / "integration-instance.template.json").write_text("{}", encoding="utf-8")
    (tmp_path / "configs/intake-candidate-v1.json").write_text(json.dumps({
        "runtime_hashes": {r".local\integration-instance.json": "0" * 64}}), encoding="utf-8")
    with pytest.raises(setup.SetupError, match="PIN_TEMPLATE_HASH_MISMATCH"):
        setup.load_pin(tmp_path)


def test_another_install_path_requires_separate_pin_approval(tmp_path, release):
    pin, _ = release
    with pytest.raises(setup.SetupError, match="INSTALL_PATH_REQUIRES_APPROVED_PIN"):
        setup.validate_root(tmp_path, pin)


@pytest.mark.parametrize("relative", setup.EXISTING_INSTANCE_PATHS)
def test_existing_instance_files_are_preserved(tmp_path, relative):
    target = tmp_path / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"existing-user-data")
    with pytest.raises(setup.SetupError, match="EXISTING_INSTANCE_PRESERVED"):
        setup.assert_fresh(tmp_path)
    assert target.read_bytes() == b"existing-user-data"


def test_dependency_cache_does_not_count_as_an_existing_database(tmp_path):
    (tmp_path / ".local/cache/pip").mkdir(parents=True)
    setup.assert_fresh(tmp_path)


def test_occupied_port_preserves_the_listener():
    with patch.object(setup, "occupied", side_effect=lambda port: port == 3307):
        with pytest.raises(setup.SetupError, match="EXISTING_LISTENER_PRESERVED"):
            setup.assert_ports_clear()


def test_generated_secrets_are_private_and_pin_bytes_are_unchanged(tmp_path, release):
    pin, raw = release
    documents = setup.configuration_documents(setup.APP_ROOT, pin, raw)
    assert documents[".local/integration-instance.json"] == raw
    assert documents[".local/db.json"] == documents[".local/showcase/db.json"]
    db = json.loads(documents[".local/db.json"])
    admin = json.loads(documents[".local/db-admin.json"])
    auth = json.loads(documents[".local/demo-auth.json"])
    values = [db["password"], admin["password"], auth["password"], auth["jwt_secret"]]
    assert len(set(values)) == 4 and all(len(value) >= 32 for value in values)
    assert all(value.encode() not in documents[".env"] for value in values)
    setup.write_documents(tmp_path, documents)
    assert (tmp_path / ".local/integration-instance.json").read_bytes() == raw
    worker = json.loads(documents[".local/main-intake-worker.json"])
    assert worker["schema_name"] == pin["schemas"][0]
    assert worker["dispatch_enabled"] and worker["dispatch_commit_enabled"]
    assert worker["sla_enabled"] is False
    assert setup.bootstrap_sql(pin, documents).count(b"CREATE DATABASE") == 1
    assert not any((tmp_path / name).exists() for name in ["evidence", "datasets", "backend"])


def test_generated_configuration_passes_existing_launcher_contract(release):
    spec = importlib.util.spec_from_file_location("clone_launcher_contract", Path(__file__).with_name("demo_launcher.py"))
    launcher = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = launcher
    try:
        spec.loader.exec_module(launcher)
        pin, raw = release
        documents = {setup.APP_ROOT / name: data for name, data in
                     setup.configuration_documents(setup.APP_ROOT, pin, raw).items()}
        original_read = Path.read_bytes
        original_text = Path.read_text
        original_is_file = Path.is_file

        def read_bytes(path):
            return documents[path] if path in documents else original_read(path)

        def read_text(path, *args, **kwargs):
            return documents[path].decode("utf-8-sig") if path in documents else original_text(path, *args, **kwargs)

        with patch.object(Path, "read_bytes", read_bytes), patch.object(Path, "read_text", read_text), \
                patch.object(Path, "is_file", lambda path: True if path == setup.APP_ROOT / ".local/mysql-data/auto.cnf"
                             else original_is_file(path)):
            launcher.validate(launcher.profile(5173))
    finally:
        sys.modules.pop(spec.name, None)


def test_all_config_destinations_checked_before_the_first_write(tmp_path):
    (tmp_path / ".env").write_bytes(b"existing-env")
    with pytest.raises(setup.SetupError, match="CONFIG_ALREADY_EXISTS"):
        setup.write_documents(tmp_path, {".local/new.json": b"{}", ".env": b"replacement"})
    assert not (tmp_path / ".local/new.json").exists()
    assert (tmp_path / ".env").read_bytes() == b"existing-env"


def test_config_cannot_escape_the_new_instance(tmp_path):
    with pytest.raises(setup.SetupError, match="CONFIG_PATH_OUTSIDE_PROJECT"):
        setup.write_documents(tmp_path, {"../outside.json": b"{}"})


def test_write_new_does_not_overwrite(tmp_path):
    path = tmp_path / "private.json"
    setup.write_new(path, b"original")
    with pytest.raises(FileExistsError):
        setup.write_new(path, b"replacement")
    assert path.read_bytes() == b"original"


@pytest.mark.parametrize("member", ["../escape", "/absolute", "root/../escape", "root/C:/escape"])
def test_zip_traversal_is_rejected_before_extraction(tmp_path, member):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("root/valid.txt", "valid")
        package.writestr(member, "invalid")
    destination = tmp_path / "unpacked"
    with pytest.raises(setup.SetupError, match="UNSAFE_ARCHIVE_MEMBER"):
        setup.safe_extract(archive, destination, "root")
    assert not destination.exists()


def test_duplicate_case_insensitive_zip_member_is_rejected(tmp_path):
    archive = tmp_path / "duplicate.zip"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("root/file.txt", "one")
        package.writestr("root/FILE.txt", "two")
    with pytest.raises(setup.SetupError, match="UNSAFE_ARCHIVE_MEMBER"):
        setup.safe_extract(archive, tmp_path / "unpacked", "root")


def test_pinned_archive_extracts_without_external_writes(tmp_path):
    archive = tmp_path / "good.zip"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("root/file.txt", "content")
    setup.safe_extract(archive, tmp_path / "unpacked", "root")
    assert (tmp_path / "unpacked/root/file.txt").read_text() == "content"


def test_existing_archive_mismatch_never_downloads_or_overwrites(tmp_path):
    target = tmp_path / ".runtime/downloads/tool.zip"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"existing")
    with patch.object(setup, "urlopen") as network:
        with pytest.raises(setup.SetupError, match="EXISTING_ARCHIVE_MISMATCH"):
            setup.fetch_archive(tmp_path, {"file": "tool.zip", "sha256": "0" * 64, "bytes": 8}, None)
    network.assert_not_called()
    assert target.read_bytes() == b"existing"


def test_offline_archive_is_hash_checked(tmp_path):
    media = tmp_path / "media"
    media.mkdir()
    (media / "tool.zip").write_bytes(b"verified-bytes")
    expected = setup.hashlib.sha256(b"verified-bytes").hexdigest()
    with patch.object(setup, "urlopen") as network:
        path = setup.fetch_archive(tmp_path, {"file": "tool.zip", "sha256": expected, "bytes": 14}, media)
    assert path.read_bytes() == b"verified-bytes"
    network.assert_not_called()


def test_configure_requires_explicit_confirmation_and_does_not_call_configure(release):
    with patch.object(setup, "configure") as configure, redirect_stdout(io.StringIO()) as captured:
        assert setup.main(["--action", "configure"]) == 1
    configure.assert_not_called()
    assert "EXPLICIT_NEW_INSTANCE_FLAG_REQUIRED" in captured.getvalue()


def test_unexpected_exception_is_redacted(release):
    private = "never-print-the-real-password"
    with patch.object(setup, "load_pin", side_effect=ValueError(private)), redirect_stdout(io.StringIO()) as captured:
        assert setup.main(["--action", "plan"]) == 1
    assert private not in captured.getvalue()
    assert "SETUP_FAILED_ValueError" in captured.getvalue()
