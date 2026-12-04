import base64,io,json,tempfile,unittest,zipfile,sys
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import seiren_support as s

class SupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
        cls.pem=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    def test_opt_in_and_allowlist(self):
        with patch.object(s.usm_support,'collect_system',return_value={'os':'Windows'}) as collect:
            r=s.build_report('Title','Description')
            collect.assert_not_called()
            self.assertNotIn('system',r)
            self.assertEqual(r['description'],'Description')
            r=s.build_report('Title','Description',include_system=True,snapshot={'backend':'hid','connected':True,'playing':False,'path':'SECRET_PATH','token':'SECRET_TOKEN'})
            self.assertEqual(r['system'],{'os':'Windows'})
            self.assertIn('"backend": "hid"',r['description'])
            self.assertNotIn('SECRET',json.dumps(r))
    def test_unknown_backend_is_redacted(self):
        self.assertEqual(s.diagnostic_snapshot(backend='PRIVATE_PATH',connected=1,playing='yes'),{'backend':'unknown','connected':False,'playing':False})
    def test_bounds_and_empty_description(self):
        for desc in ('',' '*3,'x'*8000):
            with self.assertRaises(ValueError):s.build_report('Title',desc,snapshot={'backend':'hid'})
    def test_encrypted_envelope_roundtrip(self):
        r=s.build_report('Title','SECRET_DESCRIPTION')
        with tempfile.TemporaryDirectory() as d:
            pem=Path(d)/'public.pem';pem.write_bytes(self.pem)
            out=Path(d)/'test.usm.json'
            ref=s.export_report(r,out,key_path=pem)
            raw=out.read_text()
            self.assertNotIn('SECRET_DESCRIPTION',raw)
            env=json.loads(raw);p=env['payload']
            self.assertEqual(env['id'],ref);self.assertEqual(env['project'],'seiren')
            key=self.key.decrypt(base64.b64decode(p['key']),padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
            data=AESGCM(key).decrypt(base64.b64decode(p['nonce']),base64.b64decode(p['data']),f'USM1|seiren|{ref}|{p["kid"]}'.encode())
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertEqual(z.namelist(),['report.json'])
                self.assertEqual(json.loads(z.read('report.json')),r)
            with self.assertRaises(FileExistsError):s.export_report(r,out,key_path=pem)
            self.assertEqual(out.read_text(),raw)
    def test_missing_key_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'test.usm.json'
            with self.assertRaises(FileNotFoundError):s.export_report(s.build_report('a','b'),out,key_path=Path(d)/'missing.pem')
            self.assertFalse(out.exists())
    def test_links_use_fixed_destinations(self):
        with patch.object(s.webbrowser,'open',return_value=True) as op:
            self.assertTrue(s.open_link('report'));op.assert_called_once_with(s.REPORT_URL)
            with self.assertRaises(KeyError):s.open_link('https://other.invalid')

    def test_native_zip_contains_required_files(self):
        files={'system.json':{'os':'Windows'},'application.json':{'backend':'hid','connected':False,'playing':False}}
        with tempfile.TemporaryDirectory() as d:
            pem=Path(d)/'public.pem';pem.write_bytes(self.pem)
            out=Path(d)/'report.usm.json'
            env=s.prepare_native('Title','Description','',files,out,key_path=pem)
            p=env['payload'];key=self.key.decrypt(base64.b64decode(p['key']),padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
            data=AESGCM(key).decrypt(base64.b64decode(p['nonce']),base64.b64decode(p['data']),f'USM1|seiren|{env["id"]}|{p["kid"]}'.encode())
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertEqual(set(z.namelist()),{'report.json',*files})
                for name,value in files.items():self.assertEqual(json.loads(z.read(name)),value)
            self.assertNotIn('Description',out.read_text())
    def test_native_receipt_and_fixed_https(self):
        from unittest.mock import MagicMock
        envelope={'id':'test','kind':'report','payload':{}}
        with patch('urllib.request.build_opener') as opener:
            response=opener.return_value.open.return_value.__enter__.return_value
            response.status=202;response.read.return_value=b'{"id":"test","status":"queued"}'
            self.assertTrue(s.submit_native(envelope,'challenge')[0])
            req=opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,s.COMMUNITY_URL+'api/submit')
            self.assertEqual(json.loads(req.data)['token'],'challenge')
            response.read.return_value=b'{"id":"different","status":"queued"}'
            self.assertFalse(s.submit_native(envelope,'challenge')[0])
    def test_local_form_escapes_preview(self):
        import support_native
        page=support_native.form_page({'system.json':{'os':'<script>bad</script>'},'application.json':{}},draft={'description':'</textarea><script>bad</script>'})
        self.assertIn('checked disabled',page)
        self.assertIn('&lt;script&gt;bad&lt;/script&gt;',page)
        self.assertNotIn('<script>bad</script>',page)

    def test_transport_error_is_specific_and_redacted(self):
        import ssl,urllib.error
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect=urllib.error.URLError(ssl.SSLCertVerificationError(1,'PRIVATE_PATH'))
            ok,msg=s.submit_native({'id':'test'},'SECRET_TOKEN')
            self.assertFalse(ok)
            self.assertIn('HTTPS submit',msg)
            self.assertIn('SSLCertVerificationError',msg)
            self.assertNotIn('PRIVATE_PATH',msg)
            self.assertNotIn('SECRET_TOKEN',msg)
            self.assertIn('SSLCertVerificationError',s.health_probe()[1])
    def test_bad_receipt_is_distinguished(self):
        with patch('urllib.request.build_opener') as opener:
            r=opener.return_value.open.return_value.__enter__.return_value
            r.status=202;r.read.return_value=b'PRIVATE_INVALID_JSON'
            ok,msg=s.submit_native({'id':'test'},'token')
            self.assertFalse(ok)
            self.assertIn('decode receipt',msg)
            self.assertIn('JSONDecodeError',msg)
            self.assertNotIn('PRIVATE_INVALID_JSON',msg)
    def test_health_probe_never_posts(self):
        with patch('urllib.request.build_opener') as opener:
            r=opener.return_value.open.return_value.__enter__.return_value
            r.status=200;r.read.return_value=b'{"service":"usm","submissionsEnabled":true}'
            self.assertEqual(s.health_probe(),(True,'HTTP 200; submissions enabled'))
            request=opener.return_value.open.call_args.args[0]
            self.assertEqual(request.get_method(),'GET')
            self.assertEqual(request.full_url,s.COMMUNITY_URL+'api/health')
            self.assertIsNone(request.data)

    def test_native_trust_context_is_scoped_and_strict(self):
        import ssl,urllib.request
        from unittest.mock import MagicMock
        original=ssl.SSLContext
        context=MagicMock()
        with patch.object(s.truststore,'SSLContext',return_value=context) as factory, patch('urllib.request.build_opener') as opener:
            s.support_opener()
            factory.assert_called_once_with(ssl.PROTOCOL_TLS_CLIENT)
            self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
            self.assertIs(context.check_hostname,True)
            handlers=opener.call_args.args
            self.assertIsInstance(handlers[0],s.NoRedirect)
            self.assertIsInstance(handlers[1],urllib.request.HTTPSHandler)
            self.assertIs(handlers[1]._context,context)
        self.assertIs(ssl.SSLContext,original)
    def test_both_requests_use_native_context(self):
        with patch.object(s,'support_opener') as factory:
            r=factory.return_value.open.return_value.__enter__.return_value
            r.status=200;r.read.return_value=b'{"service":"usm","submissionsEnabled":true}'
            self.assertTrue(s.health_probe()[0])
            r.status=202;r.read.return_value=b'{"id":"test","status":"queued"}'
            self.assertTrue(s.submit_native({'id':'test'},'token')[0])
            self.assertEqual(factory.call_count,2)
    def test_native_context_failure_has_no_insecure_fallback(self):
        with patch.object(s.truststore,'SSLContext',side_effect=RuntimeError('PRIVATE_CONTEXT_DETAIL')), patch('urllib.request.build_opener') as opener:
            ok,msg=s.health_probe()
            self.assertFalse(ok);self.assertIn('RuntimeError',msg)
            self.assertNotIn('PRIVATE_CONTEXT_DETAIL',msg)
            self.assertFalse(s.submit_native({'id':'test'},'token')[0])
            opener.assert_not_called()
