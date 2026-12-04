"""Ask before installing a verified update; check on startup and once a day."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from tkinter import messagebox
import sec_update as u

CHECK_INTERVAL = 24 * 60 * 60
TICK_MS = 60 * 1000


def installed():
    if os.name != 'nt' or not getattr(sys, 'frozen', False):
        return False
    root = Path(sys.executable).resolve().parent
    return (root/'unins000.exe').is_file() and (root/'SECUpdateHelper.exe').is_file() and u.PUBLIC.is_file()


def ask_install(root, version):
    text = ('Seiren Emote Controller '+version+' is available.\n\n'
            'Download and install the update now? SEC will restart after installation.')
    if os.name == 'nt' and root.state() == 'withdrawn':
        # A tray-only startup has no visible Tk owner. Make the question
        # visible without opening the main application window.
        import ctypes
        flags = 0x4 | 0x20 | 0x100 | 0x10000 | 0x40000
        return ctypes.windll.user32.MessageBoxW(None, text, 'SEC Update available', flags) == 6
    return messagebox.askyesno('SEC Update available', text, default='no', parent=root)


class Updates:
    def __init__(self, app):
        self.app = app
        self.busy = False
        self.ready = None
        self.next_check = 0

    def toggle(self, key):
        if key != 'update_check':
            return
        self.app.config[key] = not self.app.config[key]
        self.app._persist()
        enabled = self.app.config[key]
        self.app.status.set('Automatic update checks: '+('enabled' if enabled else 'disabled'))
        if enabled:
            self.check()

    def startup_check(self):
        self.tick()

    def tick(self):
        if getattr(self.app, 'closing', False):
            return
        self.app.root.after(TICK_MS, self.tick)
        # Compare wall-clock deadlines instead of counting awake timer ticks:
        # after sleep, check once the next callback runs, without catch-up loops.
        if self.app.config['update_check'] and time.time() >= self.next_check:
            self.check()

    def check(self, manual=False):
        if self.busy or self.ready:
            if manual:
                self.app.status.set('Update already in progress.')
            return
        self.busy = True
        self.next_check = time.time() + CHECK_INTERVAL

        def worker():
            try:
                v = u.latest(u.current_version())
                self.app.queue.put(('update_checked', v, manual, None))
            except Exception as exc:
                self.app.queue.put(('update_checked', None, manual, type(exc).__name__))

        threading.Thread(target=worker, daemon=True, name='SEC-UpdateCheck').start()

    def support_open(self):
        support = getattr(self.app, '_support_process', None)
        return support is not None and support.poll() is None

    def checked(self, v, manual, error):
        # Keep busy until the prompt is resolved, including nested Tk events.
        self.busy = True
        if error or not v:
            self.busy = False
            if manual:
                if error:
                    messagebox.showwarning('SEC Updates', 'Update check failed: '+error, parent=self.app.root)
                else:
                    messagebox.showinfo('SEC Updates', 'You are up to date.', parent=self.app.root)
            return
        # Disabling automatic checks while an in-flight check finishes must
        # not bring up an unsolicited question.
        if not manual and not self.app.config['update_check']:
            self.busy = False
            return
        self.app.status.set('SEC '+v+' available.')
        if not installed():
            self.busy = False
            if manual:
                messagebox.showinfo('SEC Updates', 'Version '+v+' is available. Automatic installation requires an installed, signed SEC build.', parent=self.app.root)
            else:
                self.app.tray.notify('SEC '+v+' is available. Install it from GitHub Releases.')
            return
        if self.support_open():
            self.busy = False
            if manual:
                messagebox.showwarning('SEC Updates', 'Close the support report before installing.', parent=self.app.root)
            else:
                self.app.tray.notify('SEC '+v+' is available. Close the report and use Check for updates.')
            return
        if not ask_install(self.app.root, v) or getattr(self.app, 'closing', False):
            self.busy = False
            return
        self.app.status.set('Downloading and verifying SEC '+v+'...')

        def worker():
            d = None
            try:
                d = Path(tempfile.mkdtemp(prefix='SEC-update-'))
                m = u.stage(v, u.current_version(), d)
                shutil.copyfile(Path(sys.executable).resolve().parent/'SECUpdateHelper.exe', d/'SECUpdateHelper.exe')
                self.app.queue.put(('update_staged', d, m, None))
            except Exception as exc:
                if d is not None:
                    shutil.rmtree(d, ignore_errors=True)
                self.app.queue.put(('update_staged', None, None, type(exc).__name__))

        threading.Thread(target=worker, daemon=True, name='SEC-UpdateDownload').start()

    def staged(self, d, m, error):
        self.busy = False
        if error:
            self.app.status.set('Update verification/download failed: '+error)
            messagebox.showwarning('SEC Updates', 'Update blocked: '+error, parent=self.app.root)
            return
        if self.support_open():
            shutil.rmtree(d, ignore_errors=True)
            messagebox.showwarning('SEC Updates', 'Close the support report and check for updates again.', parent=self.app.root)
            return
        self.ready = (d, m)
        self.app.status.set('Verified update '+m['version']+' ready.')
        # The user already approved this exact version; no second prompt.
        self.app.exit(install_update=True)

    def launch_after_exit(self, explicit=False):
        if not self.ready:
            return
        d, m = self.ready
        self.ready = None
        if not explicit or self.support_open():
            shutil.rmtree(d, ignore_errors=True)
            return
        try:
            signed = u.validate_manifest((d/u.MANIFEST).read_bytes(), (d/u.SIGNATURE).read_bytes(), u.current_version(), expected=m['version'])
            u.verify_file(d/signed['asset'], signed)
            command = [str(d/'SECUpdateHelper.exe'), str(os.getpid()), str(Path(sys.executable).resolve().parent), '--restart']
            if getattr(self.app, '_update_restart_tray', False):
                command.append('--tray')
            subprocess.Popen(command, cwd=str(d), close_fds=True, env={**os.environ, 'PYINSTALLER_RESET_ENVIRONMENT':'1'})
        except Exception:
            shutil.rmtree(d, ignore_errors=True)
            if os.name == 'nt':
                import ctypes
                ctypes.windll.user32.MessageBoxW(None, 'The verified update could not be started. Open SEC and check for updates again.', 'SEC Updates', 0x10)

def app_mutex():
    """Keep Inno Setup from modifying files while any packaged SEC process is active."""
    if os.name!='nt' or not getattr(sys,'frozen',False):return None
    import ctypes
    from ctypes import wintypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]
    k.CreateMutexW.restype=wintypes.HANDLE
    handle=k.CreateMutexW(None,False,'Local\\SEC-Application-D2183FF9')
    if not handle:raise OSError('Cannot create application mutex')
    return handle
