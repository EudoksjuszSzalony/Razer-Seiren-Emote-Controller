import io,json,sys,unittest,zipfile,subprocess
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import sec_telemetry as t
import sec_telemetry_schema as schema
import support_ipc as ipc
import seiren_support as support
import usm_support

class TelemetryTests(unittest.TestCase):
    def test_bounded_history_and_redaction(self):
        clock=[100.]
        state=t.SessionTelemetry(clock=lambda:clock[0])
        for i in range(60):
            clock[0]+=.01
            state.record('frame_transfer_failed',OSError('PRIVATE_PATH SECRET_TOKEN'))
            state.count('transfer_failures')
        for i in range(110):
            clock[0]+=.01
            state.record('playback_started')
        state.record('PRIVATE_PATH')
        state.count('SECRET_TOKEN')
        files=state.snapshot()
        self.assertEqual(len(files['events.json']['items']),100)
        self.assertEqual(len(files['errors.json']['items']),50)
        self.assertEqual(files['errors.json']['dropped'],10)
        self.assertEqual(files['events.json']['dropped'],71)
        self.assertEqual(files['playback.json']['transfer_failures'],60)
        self.assertNotIn('PRIVATE_PATH',json.dumps(files))
        self.assertNotIn('SECRET_TOKEN',json.dumps(files))
        self.assertEqual(schema.validate_telemetry(files),files)
        files['errors.json']['items'][0]['code']='modified'
        self.assertEqual(state.snapshot()['errors.json']['items'][0]['code'],'frame_transfer_failed')
    def test_snapshot_pipe_and_limits(self):
        app={'backend':'hid','connected':False,'playing':False}
        files=t.SessionTelemetry().snapshot()
        raw=ipc.encode(app,files)
        self.assertEqual(ipc.read(io.BytesIO(raw)),{'application':app,'telemetry':files})
        for bad in (b'',b'x'*(ipc.MAX_IPC+1),b'{"application":{}}'):
            with self.assertRaises((ValueError,TypeError)):ipc.read(io.BytesIO(bad))
    def test_real_child_pipe(self):
        app={'backend':'hid','connected':False,'playing':False}
        data=ipc.encode(app,t.SessionTelemetry().snapshot())
        result=subprocess.run([sys.executable,'-c','import support_ipc; print(support_ipc.read_stdin()["application"]["backend"])'],
            cwd=Path(__file__).resolve().parents[1],input=data,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.strip(),b'hid')
    def test_new_archive_and_preview(self):
        import support_native
        snapshot={'backend':'hid','connected':False,'playing':False}
        files=support.diagnostic_files(snapshot,t.SessionTelemetry().snapshot())
        self.assertEqual(set(files),{'system.json','application.json'}|schema.TELEMETRY_FILES)
        report=usm_support.build_report(title='test',description='test',app_version='test')
        with zipfile.ZipFile(io.BytesIO(usm_support.pack_report(report,files))) as z:
            self.assertEqual(set(z.namelist()),{'report.json'}|set(files))
        page=support_native.form_page(files)
        self.assertEqual(page.count('checked disabled'),5)
        self.assertIn('errors.json',page)
    def test_unknown_exception_type_redacted(self):
        class PrivateClass(Exception):pass
        state=t.SessionTelemetry()
        state.record('connect_failed',PrivateClass('secret'))
        self.assertEqual(state.snapshot()['errors.json']['items'][0]['error'],'OtherError')
    def test_hid_failure_hook_does_not_collect_message(self):
        from seiren_emote_gui import App
        app=object.__new__(App)
        app.telemetry=t.SessionTelemetry()
        app.backend=MagicMock()
        app.backend.get.return_value='hid'
        app.device=app.client=app.rgb_cls=None
        app._update_connection_indicator=MagicMock()
        app.status=MagicMock()
        with patch('seiren_emote_gui.bridge.connect_backend',side_effect=OSError('SECRET_USB_PATH')) as connect:
            self.assertFalse(app.connect(silent=True))
            connect.assert_called_once_with('hid')
        snapshot=app.telemetry.snapshot()
        self.assertEqual(snapshot['errors.json']['items'][-1]['code'],'connect_failed')
        self.assertNotIn('SECRET_USB_PATH',json.dumps(snapshot))
