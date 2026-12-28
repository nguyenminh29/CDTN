"""Fresh Windows installation of the pinned main release, with no candidate edits.

Only plan is read-only. tools/configure refuse existing instance/configuration.
Private values never appear in command arguments, stdout or public receipts.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
from importlib import metadata as package_metadata
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import socket
import stat
import struct
import subprocess
import sys
import time
from urllib.request import urlopen
import uuid
import zipfile


APP_ROOT = Path(__file__).resolve().parents[1]
PIN_KEYS = {
    "version", "port", "schemas", "datadir", "executable", "executable_sha256",
    "migration", "server_version", "production_cutover_approved",
}
EXISTING_INSTANCE_PATHS = (
    ".env", ".local/mysql-data", ".local/my.ini", ".local/db.json",
    ".local/db-admin.json", ".local/demo-auth.json", ".local/showcase",
    ".local/integration-instance.json", ".local/main-intake-worker.json",
    ".local/main-intake-worker", ".local/mysql-init.sql", ".local/mysql-error.log",
    ".local/mysql.pid", ".local/mysql-process-id", ".local/clone-install-owner.json",
)


class SetupError(RuntimeError):
    """Only stable public codes may be printed by the CLI."""


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def physical(path: Path) -> None:
    for item in (path, *path.parents):
        if item.exists() and (item.is_symlink() or item.is_junction()):
            raise SetupError("REPARSE_POINT_REFUSED")


def load_pin(root: Path) -> tuple[dict, bytes]:
    raw = (root / "configs/install/integration-instance.template.json").read_bytes()
    cfg = read_json(root / "configs/intake-candidate-v1.json")
    expected = cfg["runtime_hashes"][r".local\integration-instance.json"]
    if hashlib.sha256(raw).hexdigest() != expected:
        raise SetupError("PIN_TEMPLATE_HASH_MISMATCH")
    pin = json.loads(raw)
    if (set(pin) != PIN_KEYS or pin["port"] != 3307
            or pin["migration"] != "p4_003_intake" or pin["server_version"] != "8.4.13"
            or len(pin["schemas"]) != 1
            or not re.fullmatch(r"helpdesk_p5_test_[a-f0-9]{12}", pin["schemas"][0])):
        raise SetupError("UNSUPPORTED_RELEASE_PIN")
    return pin, raw


def validate_root(root: Path, pin: dict) -> None:
    expected = Path(pin["datadir"]).parents[1]
    physical(root)
    physical(root / ".local")
    physical(root / ".runtime")
    if root.resolve() != expected or expected.drive.upper() != "D:":
        raise SetupError("INSTALL_PATH_REQUIRES_APPROVED_PIN")


def verify_candidate_files(root: Path, pin_raw: bytes) -> None:
    for name in ("nlp-candidate-v1.json", "intake-candidate-v1.json"):
        cfg = read_json(root / "configs" / name)
        for relative, expected in (cfg["runtime_hashes"] | cfg.get("original_rules", {})).items():
            data = pin_raw if relative == r".local\integration-instance.json" else (root / relative).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise SetupError("RELEASE_HASH_MISMATCH")


def existing_paths(root: Path) -> list[str]:
    return [name for name in EXISTING_INSTANCE_PATHS if (root / name).exists()]


def assert_fresh(root: Path) -> None:
    if existing_paths(root):
        raise SetupError("EXISTING_INSTANCE_PRESERVED")


def occupied(port: int) -> bool:
    with socket.socket() as connection:
        connection.settimeout(0.3)
        return connection.connect_ex(("127.0.0.1", port)) == 0


def assert_ports_clear() -> None:
    if any(occupied(port) for port in (3307, 8000, 5173)):
        raise SetupError("EXISTING_LISTENER_PRESERVED")


def write_new(path: Path, data: bytes) -> None:
    physical(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def configuration_documents(root: Path, pin: dict, pin_raw: bytes) -> dict[str, bytes]:
    """Generate secrets locally; the public pin is copied byte-for-byte."""
    schema = pin["schemas"][0]
    base = dict(host="127.0.0.1", port=3307, database=schema)
    db = base | {"user": "helpdesk_app", "password": secrets.token_hex(32)}
    admin = base | {"user": "root", "password": secrets.token_hex(32)}
    auth = {"password": secrets.token_urlsafe(24), "jwt_secret": secrets.token_urlsafe(48)}
    mysql = root / ".runtime/mysql-8.4.13-winx64"
    paths = {"basedir": mysql, "datadir": root / ".local/mysql-data",
             "log-error": root / ".local/mysql-error.log", "pid-file": root / ".local/mysql.pid"}
    values = {
        "bind-address": "127.0.0.1", "port": "3307", "mysqlx": "OFF",
        "skip-name-resolve": "ON", "character-set-server": "utf8mb4",
        "collation-server": "utf8mb4_0900_ai_ci", "default-time-zone": "+00:00",
        "default-storage-engine": "InnoDB", "innodb-buffer-pool-size": "128M",
    }
    ini = "[mysqld]\n" + "\n".join(f"{k}={v.as_posix()}" for k, v in paths.items())
    ini += "\n" + "\n".join(f"{k}={v}" for k, v in values.items()) + "\n"
    worker = {
        "db_config_file": str(root / ".local/showcase/db.json"), "schema_name": schema,
        "runtime_dir": str(root / ".local/main-intake-worker"), "cpu_threads": 1,
        "poll_seconds": 1, "batch_seconds": 5, "resource_rescan_seconds": 30,
        "analysis_enabled": True, "dispatch_enabled": True,
        "dispatch_commit_enabled": True, "sla_enabled": False,
        "lease_seconds": 120, "heartbeat_seconds": 20,
    }
    return {
        ".local/db.json": json_bytes(db), ".local/showcase/db.json": json_bytes(db),
        ".local/db-admin.json": json_bytes(admin), ".local/demo-auth.json": json_bytes(auth),
        ".local/my.ini": ini.encode(), ".local/main-intake-worker.json": json_bytes(worker),
        ".local/integration-instance.json": pin_raw,
        ".env": ("HELPDESK_DB_CONFIG_FILE=.local/showcase/db.json\n"
                 'HELPDESK_CORS_ORIGINS=["http://127.0.0.1:5173"]\n'
                 "VITE_API_BASE_URL=http://127.0.0.1:8000\n"
                 "HF_HUB_OFFLINE=1\nTRANSFORMERS_OFFLINE=1\nHF_DATASETS_OFFLINE=1\n").encode(),
    }


def write_documents(root: Path, documents: dict[str, bytes]) -> None:
    # Check the complete set before creating the first file; never overwrite.
    for relative in documents:
        path = root / relative
        if not path.resolve().is_relative_to(root.resolve()):
            raise SetupError("CONFIG_PATH_OUTSIDE_PROJECT")
        physical(path)
        if path.exists():
            raise SetupError("CONFIG_ALREADY_EXISTS")
    for relative, data in documents.items():
        write_new(root / relative, data)


def fetch_archive(root: Path, entry: dict, media: Path | None) -> Path:
    destination = root / ".runtime/downloads" / entry["file"]
    physical(destination)
    if destination.exists():
        if digest(destination) != entry["sha256"] or destination.stat().st_size != entry["bytes"]:
            raise SetupError("EXISTING_ARCHIVE_MISMATCH")
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    part = destination.with_suffix(destination.suffix + ".part")
    if part.exists():
        raise SetupError("PARTIAL_DOWNLOAD_PRESERVED")
    if media is not None:
        with (media / entry["file"]).open("rb") as source, part.open("xb") as target:
            shutil.copyfileobj(source, target)
    else:
        if not entry["url"].startswith("https://"):
            raise SetupError("HTTPS_REQUIRED")
        with urlopen(entry["url"], timeout=60) as source, part.open("xb") as target:
            shutil.copyfileobj(source, target)
    if digest(part) != entry["sha256"] or part.stat().st_size != entry["bytes"]:
        raise SetupError("DOWNLOADED_ARCHIVE_MISMATCH")
    part.rename(destination)
    return destination


def safe_extract(archive: Path, destination: Path, prefix: str) -> None:
    """Reject traversal, duplicate members and symlinks before extracting anything."""
    with zipfile.ZipFile(archive) as package:
        seen = set()
        for entry in package.infolist():
            name = entry.filename.replace("\\", "/")
            parts = PurePosixPath(name).parts
            key = name.rstrip("/").casefold()
            if (not parts or parts[0] != prefix or any(x in {"..", "."} or ":" in x for x in parts)
                    or PurePosixPath(name).is_absolute() or key in seen
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise SetupError("UNSAFE_ARCHIVE_MEMBER")
            seen.add(key)
        package.extractall(destination)


def verify_tools(root: Path, pin: dict, lock: dict) -> None:
    node = root / ".runtime/node-v24.22.2-win-x64/node.exe"
    mysql = Path(pin["executable"])
    for path, expected in ((node, lock["node_executable_sha256"]), (mysql, pin["executable_sha256"])):
        physical(path)
        if not path.is_file() or digest(path) != expected:
            raise SetupError("TOOL_BINARY_MISMATCH")
    version = subprocess.check_output([str(node), "--version"], text=True).strip()
    if version != lock["node_version"]:
        raise SetupError("NODE_VERSION_MISMATCH")
    npm_cli = node.parent / "node_modules/npm/bin/npm-cli.js"
    npm_version = subprocess.check_output([str(node), str(npm_cli), "--version"], text=True).strip()
    if npm_version != lock["npm_version"]:
        raise SetupError("NPM_VERSION_MISMATCH")


def verify_python_packages(root: Path) -> None:
    for line in (root / "backend/requirements.lock.txt").read_text(encoding="utf-8").splitlines():
        if "==" not in line or line.startswith(("#", "-")):
            continue
        name, expected = line.strip().split("==", 1)
        try:
            actual = package_metadata.version(name)
        except package_metadata.PackageNotFoundError:
            raise SetupError("INSTALL_BACKEND_LOCK_FIRST") from None
        if actual != expected:
            raise SetupError("BACKEND_LOCK_MISMATCH")


def install_tools(root: Path, pin: dict, lock: dict, media: Path | None) -> None:
    assert_fresh(root)
    assert_ports_clear()
    for entry in lock["archives"]:
        archive = fetch_archive(root, entry, media)
        prefix = archive.stem
        target = root / ".runtime" / prefix
        physical(target)
        if target.exists():
            continue
        temporary = root / ".local" / ("clone-tool-extract-" + uuid.uuid4().hex)
        temporary.mkdir(parents=True, exist_ok=False)
        safe_extract(archive, temporary, prefix)
        source = temporary / prefix
        if not source.resolve().is_relative_to(temporary.resolve()) or not target.resolve().is_relative_to((root / ".runtime").resolve()):
            raise SetupError("TOOL_PATH_OUTSIDE_PROJECT")
        source.rename(target)
    verify_tools(root, pin, lock)


def bootstrap_sql(pin: dict, documents: dict[str, bytes]) -> bytes:
    admin = json.loads(documents[".local/db-admin.json"])
    db = json.loads(documents[".local/db.json"])
    # Passwords are generated hex, never supplied in shell arguments.
    if not all(re.fullmatch(r"[a-f0-9]{64}", x["password"]) for x in (admin, db)):
        raise SetupError("UNEXPECTED_GENERATED_PASSWORD")
    schema = pin["schemas"][0]
    return (f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{admin['password']}';\n"
            f"CREATE USER 'root'@'127.0.0.1' IDENTIFIED BY '{admin['password']}';\n"
            "GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION;\n"
            f"CREATE DATABASE `{schema}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;\n"
            f"CREATE USER 'helpdesk_app'@'127.0.0.1' IDENTIFIED BY '{db['password']}';\n"
            f"GRANT ALL PRIVILEGES ON `{schema}`.* TO 'helpdesk_app'@'127.0.0.1';\n").encode()


def connect_admin(documents: dict[str, bytes]):
    import pymysql
    cfg = json.loads(documents[".local/db-admin.json"])
    return pymysql.connect(**cfg, connect_timeout=2, read_timeout=5, write_timeout=5)


def verify_server(connection, root: Path, pin: dict) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT @@port, @@datadir, @@basedir, @@version, DATABASE()")
        port, data, base, version, schema = cursor.fetchone()
    if (port != pin["port"] or Path(data).resolve() != Path(pin["datadir"])
            or (Path(base) / "bin/mysqld.exe").resolve() != Path(pin["executable"])
            or version != pin["server_version"] or schema != pin["schemas"][0]):
        raise SetupError("NEW_SERVER_IDENTITY_MISMATCH")


def load_demo_module(root: Path):
    name = "_clone_demo_seed"
    spec = importlib.util.spec_from_file_location(name, root / "scripts/data/seed-clone-demo.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def initialize_schema(root: Path, documents: dict[str, bytes], *, demo: dict | None = None) -> dict | None:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import URL, create_engine, inspect, select
    sys.path.insert(0, str(root / "backend"))
    from app.core.auth import require
    from app.models import policies
    from app.platform.config import Settings
    from app.schemas.configuration import Policy
    from app.schemas.http import Activate, PolicyCreate
    from app.services.commands import execute
    from app.services.seed import seed
    from app.modules.policies.service import activate_policy, create_policy

    cfg = json.loads(documents[".local/db.json"])
    engine = create_engine(URL.create("mysql+pymysql", host=cfg["host"], port=cfg["port"],
        username=cfg["user"], password=cfg["password"], database=cfg["database"],
        query={"charset": "utf8mb4"}), hide_parameters=True,
        connect_args={"connect_timeout": 3, "read_timeout": 10, "write_timeout": 10,
                      "init_command": "SET time_zone = '+00:00'"})
    try:
        with engine.connect() as connection:
            if inspect(connection).get_table_names():
                raise SetupError("NONEMPTY_SCHEMA_PRESERVED")
            alembic = Config(str(root / "alembic.ini"))
            alembic.attributes["connection"] = connection
            command.upgrade(alembic, "p4_003_intake")
            connection.commit()
        auth = json.loads(documents[".local/demo-auth.json"])
        with engine.begin() as connection:
            seed(connection, auth["password"])
        settings = Settings(_env_file=None, db_config_file=root / ".local/db.json")
        payload = PolicyCreate(config=Policy.model_validate_json(
            (root / "configs/policy-intake-v1.json").read_text(encoding="utf-8")),
            reason="Fresh clone installation of the pinned intake policy")
        _, body = execute(engine, settings, 900, "policies:create", "clone-policy-create",
            payload.model_dump(mode="json"), lambda c, p: require(p, "policy.manage"),
            lambda c, p, _: create_policy(c, p, payload, "clone-setup"))
        activation = Activate(expected_version=1, reason="Activate the pinned policy on a new empty instance")
        execute(engine, settings, 900, f"policies:{body['id']}:activate", "clone-policy-activate",
            activation.model_dump(mode="json"), lambda c, p: require(p, "policy.manage"),
            lambda c, p, _: activate_policy(c, p, body["id"], activation, "clone-setup"))
        with engine.connect() as connection:
            version = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
            active = connection.execute(select(policies.c.version).where(policies.c.status == "ACTIVE")).scalar_one()
            if version != "p4_003_intake" or active != payload.config.version:
                raise SetupError("NEW_SCHEMA_VERIFICATION_FAILED")
        if demo is not None:
            module = load_demo_module(root)
            try:
                return module.seed_fresh_clone(engine, settings, **demo)
            except module.DemoSeedError as error:
                raise SetupError(str(error)) from None
        return None
    finally:
        engine.dispose()


def configure(root: Path, pin: dict, pin_raw: bytes, lock: dict, *, with_demo_tickets: bool = False) -> None:
    assert_fresh(root)
    assert_ports_clear()
    verify_tools(root, pin, lock)
    verify_python_packages(root)
    if not (root / "frontend/node_modules/vite/package.json").is_file():
        raise SetupError("RUN_NPM_CI_FIRST")
    sys.path.insert(0, str(root / "backend"))
    from app.nlp.encoder import verify_cache
    verify_cache()
    if with_demo_tickets:
        module = load_demo_module(root)
        try:
            module.load_dataset()
        except module.DemoSeedError as error:
            raise SetupError(str(error)) from None
    directory = root / ".local/clone-setup" / uuid.uuid4().hex
    directory.mkdir(parents=True, exist_ok=False)
    write_new(root / ".local/clone-install-owner.json", json_bytes({"run": directory.name}))
    documents = configuration_documents(root, pin, pin_raw)
    write_documents(root, documents)
    sql_file = directory / "bootstrap.sql"
    write_new(sql_file, bootstrap_sql(pin, documents))
    mysql = Path(pin["executable"])
    ini = root / ".local/my.ini"
    process = None
    normal_shutdown = False
    try:
        with (directory / "initialize.log").open("xb") as output:
            subprocess.run([str(mysql), "--defaults-file=" + str(ini), "--initialize-insecure"],
                stdout=output, stderr=subprocess.STDOUT, check=True, timeout=180,
                creationflags=subprocess.CREATE_NO_WINDOW)
        with (directory / "bootstrap.log").open("xb") as output:
            process = subprocess.Popen([str(mysql), "--defaults-file=" + str(ini), "--init-file=" + str(sql_file)],
                stdout=output, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        deadline = time.monotonic() + 90
        while True:
            if process.poll() is not None:
                raise SetupError("NEW_MYSQL_EXITED")
            try:
                with connect_admin(documents) as connection:
                    verify_server(connection, root, pin)
                break
            except SetupError:
                raise
            except Exception:
                if time.monotonic() >= deadline:
                    raise SetupError("NEW_MYSQL_START_TIMEOUT") from None
                time.sleep(0.5)
        demo = {"root": root, "pin": pin, "process": process, "run_dir": directory} if with_demo_tickets else None
        demo_result = initialize_schema(root, documents, demo=demo)
        with connect_admin(documents) as connection:
            verify_server(connection, root, pin)
            if process.poll() is not None:
                raise SetupError("BOOTSTRAP_PROCESS_CHANGED")
            with connection.cursor() as cursor:
                cursor.execute("SHUTDOWN")
        if process.wait(timeout=45) != 0:
            raise SetupError("NEW_MYSQL_SHUTDOWN_FAILED")
        normal_shutdown = True
        # This file was created by this call only; it is not historical evidence.
        sql_file.unlink()
        write_new(directory / "result.json", json_bytes({"status": "CONFIGURED", "secret_values": "not logged",
            "demo_ticket_count": demo_result["ticket_count"] if demo_result else 0}))
    finally:
        if process is not None and process.poll() is None:
            # Windows MySQL may own a monitored child. Prefer shutdown of the
            # exact newly created server, including when demo creation failed.
            try:
                with connect_admin(documents) as connection:
                    verify_server(connection, root, pin)
                    with connection.cursor() as cursor:
                        cursor.execute("SHUTDOWN")
                process.wait(timeout=45)
            except Exception:
                pass
            if process.poll() is None:
                # Original Popen handle only, never a name/port-based kill.
                process.terminate()
                process.wait(timeout=30)
        if not normal_shutdown:
            write_new(directory / "failed.json", json_bytes({"status": "FAILED_PRESERVED_FOR_REVIEW"}))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=("plan", "tools", "configure"), default="plan")
    parser.add_argument("--archive-directory", type=Path)
    parser.add_argument("--initialize-new-instance", action="store_true")
    parser.add_argument("--with-demo-tickets", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.with_demo_tickets and (args.action != "configure" or not args.initialize_new_instance):
            raise SetupError("DEMO_REQUIRES_EXPLICIT_FRESH_CONFIGURE")
        if os.name != "nt" or sys.version_info[:3] != (3, 12, 14) or struct.calcsize("P") != 8:
            raise SetupError("WINDOWS_X64_PYTHON_3_12_14_REQUIRED")
        pin, raw = load_pin(APP_ROOT)
        validate_root(APP_ROOT, pin)
        verify_candidate_files(APP_ROOT, raw)
        lock = read_json(APP_ROOT / "configs/install/toolchains.lock.json")
        if args.action == "plan":
            blockers = existing_paths(APP_ROOT)
            print(json.dumps({"status": "EXISTING_INSTANCE_PRESERVED" if blockers else "FRESH_INSTALL_ALLOWED",
                "candidate_changes": 0, "app_root": str(APP_ROOT), "existing_paths": blockers}))
            return 2 if blockers else 0
        if args.action == "tools":
            install_tools(APP_ROOT, pin, lock, args.archive_directory)
            print('Toolchains verified. No database/configuration created.')
        else:
            if not args.initialize_new_instance:
                raise SetupError("EXPLICIT_NEW_INSTANCE_FLAG_REQUIRED")
            if args.with_demo_tickets:
                configure(APP_ROOT, pin, raw, lock, with_demo_tickets=True)
            else:
                configure(APP_ROOT, pin, raw, lock)
            print('New instance configured and stopped. Credentials: .local/demo-auth.json (values not printed).')
        return 0
    except Exception as error:
        code = str(error) if type(error) is SetupError else "SETUP_FAILED_" + type(error).__name__
        print(json.dumps({"status": "FAILED", "code": code}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
