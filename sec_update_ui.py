"""Nonblocking update checks and opt-in installation on a normal SEC exit."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from tkinter import messagebox
import sec_update as u

def installed():
    if os.name!='nt' or not getattr(sys,'frozen',False):return False
    root=Path(sys.executable).resolve().parent
    return (root/'unins000.exe').is_file() and (root/'SECUpdateHelper.exe').is_file() and u.PUBLIC.is_file()

class Updates:
    def __init__(self,app):
        self.app=app
        self.busy=False
        self.ready=None
        self.manual=False

    def toggle(self,key):
        self.app.config[key]=not self.app.config[key]
        self.app._persist()
        labels={'update_check':'Automatic update check','update_install_exit':'Automatic installation on exit','update_restart':'Restart after automatic update'}
        self.app.status.set(labels[key]+(': enabled' if self.app.config[key] else ': disabled'))
        if key!='update_restart' and self.app.config[key]:self.check()

    def startup_check(self):
        if self.app.config['update_check']:self.check()

    def check(self,manual=False):
        if self.busy:
            if manual:self.app.status.set('Update check already running.')
            return
        if self.ready:
            if manual:self.offer()
            return
        self.busy=True
        def worker():
            try:
                v=u.latest(u.current_version())
                self.app.queue.put(('update_checked',v,manual,None))
            except Exception as exc:
                self.app.queue.put(('update_checked',None,manual,type(exc).__name__))
        threading.Thread(target=worker,daemon=True,name='SEC-UpdateCheck').start()

    def checked(self,v,manual,error):
        self.busy=False
        if error:
            if manual:messagebox.showwarning('SEC Updates','Update check failed: '+error,parent=self.app.root)
            return
        if not v:
            if manual:messagebox.showinfo('SEC Updates','You are up to date.',parent=self.app.root)
            return
        self.app.status.set('SEC '+v+' available.')
        if not manual:
            self.app.tray.notify('SEC '+v+' is available. Use Check for updates in the tray or Help & Support.')
        if not installed():
            if manual:messagebox.showinfo('SEC Updates','Version '+v+' is available. Automatic installation requires an installed, signed SEC build.',parent=self.app.root)
            return
        if not self.app.config['update_install_exit'] and (not manual or not messagebox.askyesno('SEC Updates','Download and verify version '+v+'? It will not install without approval.',parent=self.app.root)):return
        self.busy=True
        self.manual=manual
        def worker():
            d=None
            try:
                d=Path(tempfile.mkdtemp(prefix='SEC-update-'))
                m=u.stage(v,u.current_version(),d)
                shutil.copyfile(Path(sys.executable).resolve().parent/'SECUpdateHelper.exe',d/'SECUpdateHelper.exe')
                self.app.queue.put(('update_staged',d,m,None))
            except Exception as exc:
                if d is not None:shutil.rmtree(d,ignore_errors=True)
                self.app.queue.put(('update_staged',None,None,type(exc).__name__))
        threading.Thread(target=worker,daemon=True,name='SEC-UpdateDownload').start()

    def staged(self,d,m,error):
        self.busy=False
        if error:
            self.app.status.set('Update verification/download failed: '+error)
            if self.manual:messagebox.showwarning('SEC Updates','Update blocked: '+error,parent=self.app.root)
            return
        self.ready=(d,m)
        self.app.status.set('Verified update '+m['version']+' ready.')
        if self.manual:self.offer()
        elif self.app.config['update_install_exit']:
            self.app.tray.notify('Verified SEC '+m['version']+' is ready. It will install when you exit SEC.')

    def offer(self):
        support=getattr(self.app,'_support_process',None)
        if support is not None and support.poll() is None:
            messagebox.showwarning('SEC Updates','Close the support report before installing.',parent=self.app.root);return
        if self.ready and messagebox.askyesno('SEC Updates','Verified update ready. Exit SEC and install now?',parent=self.app.root):
            self.app.exit(install_update=True)

    def launch_after_exit(self,explicit=False):
        if not self.ready:return
        d,m=self.ready
        self.ready=None
        if not (explicit or self.app.config['update_install_exit']):
            shutil.rmtree(d,ignore_errors=True);return
        support=getattr(self.app,'_support_process',None)
        if support is not None and support.poll() is None:
            shutil.rmtree(d,ignore_errors=True);return
        try:
            signed=u.validate_manifest((d/u.MANIFEST).read_bytes(),(d/u.SIGNATURE).read_bytes(),u.current_version(),expected=m['version'])
            u.verify_file(d/signed['asset'],signed)
            command=[str(d/'SECUpdateHelper.exe'),str(os.getpid()),str(Path(sys.executable).resolve().parent)]
            if explicit or self.app.config.get('update_restart',False):
                command.append('--restart')
                if getattr(self.app,'_update_restart_tray',False):command.append('--tray')
            subprocess.Popen(command,cwd=str(d),close_fds=True,env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'})
        except Exception:
            shutil.rmtree(d,ignore_errors=True)
            if os.name=='nt':
                import ctypes
                ctypes.windll.user32.MessageBoxW(None,'The verified update could not be started. Open SEC and check for updates again.','SEC Updates',0x10)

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
