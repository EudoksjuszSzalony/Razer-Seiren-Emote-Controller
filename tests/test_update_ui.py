import queue
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import sec_update_ui as ui


class UpdateUITests(unittest.TestCase):
    def setUp(self):
        self.app = SimpleNamespace(config={'update_check':True}, root=Mock(),
            status=Mock(), tray=Mock(), queue=queue.Queue(), exit=Mock(), _persist=Mock())
        self.u = ui.Updates(self.app)

    def test_startup_and_daily_respect_preference(self):
        with patch.object(self.u, 'check') as check, patch.object(ui.time, 'time', return_value=100):
            self.app.config['update_check'] = False
            self.u.startup_check()
            check.assert_not_called()
            self.app.root.after.assert_called_once_with(ui.TICK_MS, self.u.tick)
            self.app.config['update_check'] = True
            self.u.tick()
            check.assert_called_once_with()

    def test_daily_wall_clock_deadline_and_sleep(self):
        with patch.object(ui.time, 'time', return_value=100), patch.object(ui.threading, 'Thread') as thread:
            self.u.startup_check()
            self.assertEqual(self.u.next_check, 100+ui.CHECK_INTERVAL)
            thread.assert_called_once()
            self.u.busy = False
        with patch.object(ui.time, 'time', return_value=100+ui.CHECK_INTERVAL-1), patch.object(self.u, 'check') as check:
            self.u.tick()
            check.assert_not_called()
        with patch.object(ui.time, 'time', return_value=100+ui.CHECK_INTERVAL+3600), patch.object(self.u, 'check') as check:
            self.u.tick()
            check.assert_called_once_with()

    def test_no_parallel_checks(self):
        with patch.object(ui.threading, 'Thread') as thread:
            self.u.check()
            self.u.check(manual=True)
            thread.assert_called_once()

    def test_decline_at_startup_never_downloads(self):
        with patch.object(ui, 'installed', return_value=True), patch.object(ui, 'ask_install', return_value=False) as ask, patch.object(ui.threading, 'Thread') as thread:
            self.u.checked('1.2.1', False, None)
            ask.assert_called_once_with(self.app.root, '1.2.1')
            thread.assert_not_called()
            self.app.exit.assert_not_called()
            self.assertFalse(self.u.busy)

    def test_accept_at_startup_installs_without_second_question(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with patch.object(ui, 'installed', return_value=True), patch.object(ui, 'ask_install', return_value=True) as ask, patch.object(ui.threading, 'Thread') as thread, patch.object(ui.tempfile, 'mkdtemp', return_value=d), patch.object(ui.u, 'stage', return_value={'version':'1.2.1'}), patch.object(ui.shutil, 'copyfile'):
                self.u.checked('1.2.1', False, None)
                thread.call_args.kwargs['target']()
                event = self.app.queue.get_nowait()
                self.assertEqual(event[0], 'update_staged')
                self.app.exit.assert_not_called()
                self.u.staged(*event[1:])
                self.assertEqual(self.u.ready, (root, {'version':'1.2.1'}))
                self.app.exit.assert_called_once_with(install_update=True)
                ask.assert_called_once()

    def test_manual_check_works_with_auto_disabled(self):
        self.app.config['update_check'] = False
        with patch.object(ui, 'installed', return_value=True), patch.object(ui, 'ask_install', return_value=False) as ask:
            self.u.checked('1.2.1', False, None)
            ask.assert_not_called()
            self.u.checked('1.2.1', True, None)
            ask.assert_called_once()

    def test_failed_stage_never_ready(self):
        with patch.object(ui.messagebox, 'showwarning') as warning:
            self.u.staged(None, None, 'InvalidSignature')
            warning.assert_called_once()
        self.assertIsNone(self.u.ready)
        self.app.exit.assert_not_called()

    def test_ordinary_exit_never_installs_even_with_legacy_settings(self):
        self.app.config.update(update_install_exit=True, update_restart=True)
        with tempfile.TemporaryDirectory() as d:
            stage = Path(d)/'stage'
            stage.mkdir()
            self.u.ready = (stage, {'version':'1.2.1'})
            with patch.object(ui.subprocess, 'Popen') as launch:
                self.u.launch_after_exit()
                launch.assert_not_called()
            self.assertFalse(stage.exists())

    def test_accepted_update_restarts_in_tray(self):
        self.app._update_restart_tray = True
        with tempfile.TemporaryDirectory() as d:
            stage = Path(d)
            for name in (ui.u.MANIFEST, ui.u.SIGNATURE):
                (stage/name).write_bytes(b'test')
            m = {'version':'1.2.1', 'asset':'setup.exe'}
            self.u.ready = (stage, m)
            with patch.object(ui.u, 'validate_manifest', return_value=m), patch.object(ui.u, 'verify_file'), patch.object(ui.subprocess, 'Popen') as launch:
                self.u.launch_after_exit(explicit=True)
                self.assertEqual(launch.call_args.args[0][-2:], ['--restart', '--tray'])

    def test_temp_failure_returns_error(self):
        with patch.object(ui, 'installed', return_value=True), patch.object(ui, 'ask_install', return_value=True), patch.object(ui.threading, 'Thread') as thread, patch.object(ui.tempfile, 'mkdtemp', side_effect=OSError):
            self.u.checked('1.2.1', False, None)
            thread.call_args.kwargs['target']()
        self.assertEqual(self.app.queue.get_nowait(), ('update_staged', None, None, 'OSError'))

    def test_support_open_blocks_install(self):
        self.app._support_process = Mock()
        self.app._support_process.poll.return_value = None
        with patch.object(ui, 'installed', return_value=True), patch.object(ui, 'ask_install') as ask:
            self.u.checked('1.2.1', False, None)
            ask.assert_not_called()
        with tempfile.TemporaryDirectory() as d:
            stage = Path(d)/'stage'
            stage.mkdir()
            with patch.object(ui.messagebox, 'showwarning'):
                self.u.staged(stage, {'version':'1.2.1'}, None)
            self.assertFalse(stage.exists())
            self.app.exit.assert_not_called()

    def test_hidden_window_prompt_uses_foreground_windows_dialog(self):
        import ctypes
        from types import SimpleNamespace
        self.app.root.state.return_value = 'withdrawn'
        box = Mock(return_value=6)
        with patch.object(ui.os, 'name', 'nt'), patch.object(ctypes, 'windll', SimpleNamespace(user32=SimpleNamespace(MessageBoxW=box)), create=True):
            self.assertTrue(ui.ask_install(self.app.root, '1.2.1'))
        self.assertTrue(box.call_args.args[3] & 0x10000)
        self.assertTrue(box.call_args.args[3] & 0x100)
