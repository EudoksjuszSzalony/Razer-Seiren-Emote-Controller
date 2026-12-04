
import queue
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import sec_update_ui as ui

class UpdateUITests(unittest.TestCase):
    def setUp(self):
        self.app=SimpleNamespace(config={'update_check':True,'update_install_exit':False,'update_restart':False},
            root=Mock(),status=Mock(),tray=Mock(),queue=queue.Queue(),exit=Mock(),_persist=Mock())
        self.u=ui.Updates(self.app)

    def test_startup_check_respects_preference(self):
        with patch.object(self.u,'check') as check:
            self.app.config['update_check']=False
            self.u.startup_check()
            check.assert_not_called()
            self.app.config['update_check']=True
            self.u.startup_check()
            check.assert_called_once_with()

    def test_startup_availability_without_auto_install(self):
        with patch.object(ui,'installed',return_value=True),patch.object(ui.threading,'Thread') as thread:
            self.u.checked('1.2.0',False,None)
            self.app.tray.notify.assert_called_once()
            thread.assert_not_called()
            self.app.exit.assert_not_called()

    def test_auto_staging_and_no_unexpected_exit(self):
        self.app.config['update_install_exit']=True
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch.object(ui,'installed',return_value=True),patch.object(ui.threading,'Thread') as thread,patch.object(ui.tempfile,'mkdtemp',return_value=d),patch.object(ui.u,'stage',return_value={'version':'1.2.0'}),patch.object(ui.shutil,'copyfile'):
                self.u.checked('1.2.0',False,None)
                thread.call_args.kwargs['target']()
                event=self.app.queue.get_nowait()
                self.assertEqual(event[0],'update_staged')
                self.u.staged(*event[1:])
                self.assertEqual(self.u.ready,(root,{'version':'1.2.0'}))
                self.app.exit.assert_not_called()
                self.assertEqual(self.app.tray.notify.call_count,2)

    def test_failed_stage_never_ready(self):
        self.u.staged(None,None,'InvalidSignature')
        self.assertIsNone(self.u.ready)
        self.app.exit.assert_not_called()

    def test_manual_install_requires_confirmation(self):
        self.u.ready=(Path('unused'),{'version':'1.2.0'})
        with patch.object(ui.messagebox,'askyesno',return_value=False):
            self.u.offer()
        self.app.exit.assert_not_called()
        with patch.object(ui.messagebox,'askyesno',return_value=True):
            self.u.offer()
        self.app.exit.assert_called_once_with(install_update=True)

    def test_disabling_auto_install_does_not_launch(self):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d)/'stage';stage.mkdir()
            self.u.ready=(stage,{'version':'1.2.0'})
            with patch.object(ui.subprocess,'Popen') as launch:
                self.u.launch_after_exit()
                launch.assert_not_called()
            self.assertFalse(stage.exists())

    def test_temp_failure_returns_error(self):
        self.app.config['update_install_exit']=True
        with patch.object(ui,'installed',return_value=True),patch.object(ui.threading,'Thread') as thread,patch.object(ui.tempfile,'mkdtemp',side_effect=OSError):
            self.u.checked('1.2.0',False,None)
            thread.call_args.kwargs['target']()
        self.assertEqual(self.app.queue.get_nowait(),('update_staged',None,None,'OSError'))
