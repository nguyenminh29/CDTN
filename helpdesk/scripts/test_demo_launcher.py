"""Focused lifecycle guards. No MySQL, API, worker, or model is started."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('demo_launcher', Path(__file__).with_name('demo_launcher.py'))
demo = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = demo
SPEC.loader.exec_module(demo)


def process(pid=100, parent=1, created='1000'):
    return {'ProcessId': pid, 'ParentProcessId': parent, 'CreationDate': created,
            'ExecutablePath': 'D:\\project\\python.exe', 'CommandLine': 'python app'}


class IdentityTests(unittest.TestCase):
    def test_reused_pid_is_not_owned(self):
        old = process()
        replacement = dict(old, CreationDate='2000')
        self.assertFalse(demo.alive(old, [replacement]))
        self.assertEqual(demo.tree(old, [replacement, process(101, 100, '3000')]), [])

    def test_changed_executable_and_command_are_not_owned(self):
        old = process()
        self.assertFalse(demo.alive(old, [dict(old, ExecutablePath='other.exe')]))
        self.assertFalse(demo.alive(old, [dict(old, CommandLine='other command')]))

    def test_tree_includes_grandchild_but_not_old_reused_parent_reference(self):
        root = process()
        child, grandchild = process(101, 100, '1100'), process(102, 101, '1200')
        unrelated = process(103, 100, '500')
        self.assertEqual([p['ProcessId'] for p in demo.tree(root, [root, child, grandchild, unrelated])],
                         [100, 101, 102])


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='launcher-test-', dir=demo.ROOT/'.local/tmp')
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name)
        self.addCleanup(patch.stopall)
        patch.object(demo, 'CONTROL', self.base/'control').start()
        patch.object(demo, 'physical', side_effect=lambda value: value).start()
        self.p = demo.profile(5173)
        self.p.worker_dir = self.base/'worker'
        self.p.worker_file = self.base/'worker.json'
        self.controller = demo.Launcher(self.p)

    def install_worker(self):
        record = process()
        self.controller.state['services']['worker'] = {'identity': record, 'members': [record]}
        return record

    def test_environment_does_not_inherit_other_demo_settings(self):
        with patch.dict(os.environ, {'HELPDESK_JWT_SECRET': 'other-secret', 'VITE_API_BASE_URL': 'wrong'}):
            env = self.controller.environment()
        self.assertNotIn('HELPDESK_JWT_SECRET', env)
        self.assertEqual(env['VITE_API_BASE_URL'], 'http://127.0.0.1:8000')
        self.assertEqual(env['HELPDESK_DB_CONFIG_FILE'], str(self.p.db_file))
        self.assertEqual(env['HF_HUB_OFFLINE'], '1')

    def test_foreign_port_prevents_all_startup(self):
        with patch.object(demo, 'validate'), patch.object(demo, 'processes', return_value=[]), \
                patch.object(demo, 'occupied', return_value=True), \
                patch.object(self.controller, 'launch') as launch:
            with self.assertRaisesRegex(RuntimeError, 'PORT_IN_USE'):
                self.controller.start()
            launch.assert_not_called()
        self.assertFalse(self.controller.state_file.exists())

    def test_live_worker_same_schema_prevents_second_worker(self):
        self.p.worker_file.write_text(json.dumps({'schema_name': self.p.schema}))
        existing = process()
        existing['CommandLine'] = f'python -m app.worker.main --config "{self.p.worker_file}"'
        with patch.object(demo, 'validate'), patch.object(demo, 'processes', return_value=[existing]), \
                patch.object(demo, 'occupied', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'EXISTING_WORKER_PRESERVED'):
                self.controller.start()

    def test_stale_worker_pid_is_archived_before_startup(self):
        self.p.worker_dir.mkdir()
        path = self.p.worker_dir/'worker.pid'
        path.write_text('123')
        with patch.object(demo, 'validate'), patch.object(demo, 'processes', return_value=[]), \
                patch.object(demo, 'occupied', return_value=False), \
                patch.object(self.controller, 'save', side_effect=RuntimeError('REACHED_STARTUP')):
            with self.assertRaisesRegex(RuntimeError, 'REACHED_STARTUP'):
                self.controller.start()
        self.assertFalse(path.exists())
        self.assertEqual(next(self.p.worker_dir.glob('worker.pid.stale-*')).read_text(), '123')

    def test_existing_or_reused_pid_is_preserved(self):
        self.p.worker_dir.mkdir()
        path = self.p.worker_dir/'worker.pid'
        path.write_text('123')
        with patch.object(demo, 'processes', return_value=[process(123)]):
            with self.assertRaisesRegex(RuntimeError, 'WORKER_PID_STILL_PRESENT'):
                self.controller.recover_stale_worker_pid()
        self.assertEqual(path.read_text(), '123')
        self.assertEqual(list(self.p.worker_dir.glob('worker.pid.stale-*')), [])

    def test_invalid_pid_is_preserved(self):
        self.p.worker_dir.mkdir()
        path = self.p.worker_dir/'worker.pid'
        for value in (b'', b'garbage', b'0', b'-1', b'4294967296', b'\xff'):
            with self.subTest(value=value):
                path.write_bytes(value)
                with self.assertRaisesRegex(RuntimeError, 'WORKER_PID_INVALID'):
                    self.controller.recover_stale_worker_pid()
                self.assertEqual(path.read_bytes(), value)

    def test_process_inspection_failure_preserves_pid(self):
        self.p.worker_dir.mkdir()
        path = self.p.worker_dir/'worker.pid'
        path.write_text('123')
        with patch.object(demo, 'processes', side_effect=OSError('inspection unavailable')):
            with self.assertRaises(OSError):
                self.controller.recover_stale_worker_pid()
        self.assertEqual(path.read_text(), '123')

    def test_pid_changed_during_inspection_is_preserved(self):
        self.p.worker_dir.mkdir()
        path = self.p.worker_dir/'worker.pid'
        path.write_text('123')
        def inspect():
            path.write_text('456')
            return []
        with patch.object(demo, 'processes', side_effect=inspect):
            with self.assertRaisesRegex(RuntimeError, 'WORKER_PID_CHANGED'):
                self.controller.recover_stale_worker_pid()
        self.assertEqual(path.read_text(), '456')

    def test_second_open_checks_ready_session_without_starting_again(self):
        record = self.install_worker()
        self.controller.state['ready'] = True
        with patch.object(demo, 'validate'), patch.object(demo, 'processes', return_value=[record]), \
                patch.object(self.controller, 'verify_listeners') as verify, \
                patch.object(self.controller, 'wait_http') as http, \
                patch.object(self.controller, 'worker_ready') as ready, \
                patch.object(self.controller, 'launch') as launch:
            self.controller.start()
            verify.assert_called_once()
            self.assertEqual(http.call_count, 2)
            ready.assert_called_once()
            launch.assert_not_called()

    def test_partial_session_requires_stop_before_restart(self):
        record = self.install_worker()
        with patch.object(demo, 'validate'), patch.object(demo, 'processes', return_value=[record]):
            with self.assertRaisesRegex(RuntimeError, 'PARTIAL_START'):
                self.controller.start()

    def test_stop_without_receipt_does_not_touch_processes(self):
        with patch.object(demo, 'processes') as snapshot, \
                patch.object(self.controller, 'stop_service') as stop:
            self.controller.stop()
            snapshot.assert_not_called()
            stop.assert_not_called()

    def test_busy_worker_blocks_api_and_database_shutdown(self):
        record = self.install_worker()
        self.p.worker_dir.mkdir()
        (self.p.worker_dir/'worker.pid').write_text('100')
        with patch.object(demo, 'processes', return_value=[record]), \
                patch.object(demo.time, 'monotonic', side_effect=[0, 121]), \
                patch.object(self.controller, 'stop_service') as stop:
            with self.assertRaisesRegex(RuntimeError, 'WORKER_BUSY'):
                self.controller.stop()
            stop.assert_not_called()
        self.assertTrue((self.p.worker_dir/'stop').exists())

    def test_stop_leaves_preexisting_database_running(self):
        self.install_worker()
        with patch.object(demo, 'processes', return_value=[]), \
                patch.object(demo, 'occupied', return_value=True), \
                patch.object(self.controller, 'stop_service') as stop, \
                patch.object(self.controller, 'db_connect') as connect:
            self.controller.stop()
            self.assertEqual([call.args[0] for call in stop.call_args_list], ['worker', 'frontend', 'api'])
            connect.assert_not_called()

    def test_replaced_mysql_identity_blocks_sql_shutdown(self):
        record = process()
        self.controller.state['services']['mysql'] = {'identity': record, 'members': [record]}
        with patch.object(demo, 'processes', return_value=[dict(record, CreationDate='2000')]), \
                patch.object(demo, 'occupied', return_value=True), \
                patch.object(self.controller, 'stop_service'), \
                patch.object(self.controller, 'db_connect') as connect:
            with self.assertRaisesRegex(RuntimeError, 'MYSQL_OWNER_CHANGED'):
                self.controller.stop()
            connect.assert_not_called()

    def test_database_with_external_connection_is_not_shutdown(self):
        record = process()
        self.controller.state['services']['mysql'] = {'identity': record, 'members': [record]}
        result = type('Result', (), {'stdout': '1'})()
        with patch.object(demo, 'processes', return_value=[record]), \
                patch.object(demo, 'occupied', return_value=True), \
                patch.object(demo.subprocess, 'run', return_value=result), \
                patch.object(demo.subprocess, 'CREATE_NO_WINDOW', 0, create=True), \
                patch.object(self.controller, 'stop_service'), \
                patch.object(self.controller, 'db_connect') as connect:
            with self.assertRaisesRegex(RuntimeError, 'MYSQL_STILL_IN_USE'):
                self.controller.stop()
            connect.assert_not_called()

    def test_failed_start_cleans_only_recorded_session(self):
        with patch.object(demo, 'validate'), patch.object(demo, 'processes', return_value=[]), \
                patch.object(demo, 'occupied', return_value=False), \
                patch.object(self.controller, 'launch', side_effect=RuntimeError('START_FAILED')), \
                patch.object(self.controller, 'refresh_members'), \
                patch.object(self.controller, 'stop') as stop:
            with self.assertRaisesRegex(RuntimeError, 'START_FAILED'):
                self.controller.start()
            stop.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
