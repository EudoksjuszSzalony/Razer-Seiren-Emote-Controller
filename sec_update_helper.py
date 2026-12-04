"""Frozen helper runs outside the install directory after SEC has exited."""
import argparse
import os
import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys
import sec_update as u

def wait_parent(pid):
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
    k.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];k.WaitForSingleObject.restype=wintypes.DWORD
    k.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=k.OpenProcess(0x00100000,False,pid)
    if not handle:
        if ctypes.get_last_error()==87:return
        raise OSError('Cannot confirm SEC exit')
    try:
        if k.WaitForSingleObject(handle,60000)!=0:raise OSError('SEC still running')
    finally:k.CloseHandle(handle)

def restart_command(root,expected,tray=False):
    root=Path(root)
    exe=root/'SeirenEmoteController.exe'
    if not exe.is_file() or (root/'_internal'/'VERSION').read_text(encoding='ascii').strip()!=expected:
        raise ValueError('Updated application version mismatch')
    return [str(exe)]+(['--tray'] if tray else [])

def main():
    p=argparse.ArgumentParser();p.add_argument('pid',type=int);p.add_argument('install_root',type=Path)
    p.add_argument('--restart',action='store_true');p.add_argument('--tray',action='store_true');a=p.parse_args()
    if not getattr(sys,'frozen',False):raise SystemExit('Packaged helper required')
    d=Path(sys.executable).resolve().parent
    try:
        wait_parent(a.pid)
        root=a.install_root.resolve()
        if not (root/'SeirenEmoteController.exe').is_file() or not (root/'unins000.exe').is_file():
            raise ValueError('Installed SEC missing')
        if (root/'_internal'/'VERSION').read_text(encoding='ascii').strip()!=u.current_version():
            raise ValueError('Installed version changed after staging')
        m=u.validate_manifest((d/u.MANIFEST).read_bytes(),(d/u.SIGNATURE).read_bytes(),u.current_version())
        setup=d/m['asset'];u.verify_file(setup,m)
        result=subprocess.run([str(setup),'/SILENT','/SP-','/NORESTART','/NOCLOSEAPPLICATIONS','/NORESTARTAPPLICATIONS','/TASKS=','/RESTARTEXITCODE=3010','/DIR='+str(root)],check=False)
        if result.returncode!=0:raise RuntimeError('Installer exit '+str(result.returncode))
        command=restart_command(root,m['version'],a.tray)
        for path in (setup,d/u.MANIFEST,d/u.SIGNATURE):
            try:path.unlink()
            except OSError:pass
        if a.restart:
            try:subprocess.Popen(command,cwd=str(root),close_fds=True,env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'})
            except OSError:
                ctypes.windll.user32.MessageBoxW(None,'Update installed, but SEC could not restart. Launch it manually.','SEC Update',0x30)
        else:
            ctypes.windll.user32.MessageBoxW(None,'Update installed. Start SEC again when ready.','SEC Update',0x40)
    except Exception:
        ctypes.windll.user32.MessageBoxW(None,'Update could not be completed. No automatic retry. Open SEC to check again.','SEC Update',0x10)
        raise SystemExit(1)
if __name__=='__main__':main()
