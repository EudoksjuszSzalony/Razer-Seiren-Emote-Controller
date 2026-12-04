import io,json,tempfile,unittest,subprocess,sys
from pathlib import Path
import sec_crash
import sec_telemetry
import support_ipc
import sec_telemetry_schema as schema
import seiren_support
import usm_support
import zipfile

class CrashTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.t=sec_telemetry.SessionTelemetry()
    def journal(self):
        j=sec_crash.CrashJournal(self.root,self.t,interval=3600)
        self.addCleanup(j.finish,clean=True)
        return j
    def test_normal_exit_not_recovered(self):
        j=self.journal();self.assertTrue(j.available);j.finish(clean=True)
        self.assertFalse(j.active.exists())
        self.assertIsNone(self.journal().recovered())
    def test_unclean_and_exception_recovered(self):
        j=self.journal();self.t.record('connect_failed',RuntimeError('PRIVATE_PATH'))
        self.t.count('transfer_failures')
        j.finish(clean=False,exc=OSError('SECRET_TEXT'))
        self.assertTrue(j.active.exists())
        j2=self.journal();r=j2.recovered()
        self.assertEqual(r['reason'],'uncaught_exception')
        self.assertEqual(r['exception'],'OSError')
        self.assertEqual(r['playback']['transfer_failures'],1)
        self.assertNotIn('SECRET_TEXT',json.dumps(r))
        self.assertNotIn('PRIVATE_PATH',json.dumps(r))
        self.assertTrue(j2.discard());self.assertIsNone(j2.recovered())
    def test_single_owner(self):
        first=self.journal()
        other=self.journal()
        self.assertTrue(first.available);self.assertFalse(other.available)
        other.finish(clean=True);self.assertTrue(first.active.exists())
    def test_real_process_kill_recovers_checkpoint(self):
        code="import sys,time; from pathlib import Path; from sec_crash import CrashJournal; from sec_telemetry import SessionTelemetry; t=SessionTelemetry(); t.record('connect_failed',OSError('private')); j=CrashJournal(Path(sys.argv[1]),t); assert j.available; print('ready',flush=True); time.sleep(120)"
        proc=subprocess.Popen([sys.executable,'-c',code,str(self.root)],cwd=Path(__file__).resolve().parents[1],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            import time
            deadline=time.monotonic()+10
            while not (self.root/'session-active.json').exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.02)
            self.assertIsNone(proc.poll())
            self.assertTrue((self.root/'session-active.json').exists())
            proc.kill();proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        j=self.journal();r=j.recovered()
        self.assertEqual(r['reason'],'unclean_exit')
        self.assertIsNone(r['exception'])
        self.assertEqual(r['errors']['items'][-1]['code'],'connect_failed')
    def test_bad_checkpoint_is_ignored(self):
        (self.root/'session-active.json').write_text('{"secret":"not allowed"}')
        j=self.journal();self.assertTrue(j.available);self.assertIsNone(j.recovered())
    def test_crash_ipc_and_archive(self):
        j=self.journal();j.finish(clean=False)
        r=self.journal().recovered()
        app={'backend':'hid','connected':False,'playing':False}
        snapshot=self.t.snapshot()
        self.assertEqual(support_ipc.read(io.BytesIO(support_ipc.encode(app,snapshot,r)))['crash'],r)
        files=seiren_support.diagnostic_files(app,snapshot,r)
        report=usm_support.build_report(title='test',description='test',app_version='test')
        with zipfile.ZipFile(io.BytesIO(usm_support.pack_report(report,files))) as z:
            self.assertEqual(json.loads(z.read('crash.json')),r)
        with self.assertRaises(ValueError):schema.validate_crash({**r,'exception':'private'})

class RestartTests(unittest.TestCase):
    def test_restart_requires_expected_installed_version(self):
        from sec_update_helper import restart_command
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'_internal').mkdir()
            (root/'_internal'/'VERSION').write_text('1.2.0')
            exe=root/'SeirenEmoteController.exe';exe.write_bytes(b'fake')
            self.assertEqual(restart_command(root,'1.2.0',True),[str(exe),'--tray'])
            with self.assertRaises(ValueError):restart_command(root,'1.3.0')
