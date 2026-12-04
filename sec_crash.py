"""Local, bounded previous-session checkpoint, never a raw crash dump."""
import json
import os
import threading
from pathlib import Path
import sec_telemetry_schema as schema

MAX_CHECKPOINT=16_384

def load(path):
    try:
        with path.open('rb') as f:raw=f.read(MAX_CHECKPOINT+1)
        if len(raw)>MAX_CHECKPOINT:return None
        return schema.validate_crash(json.loads(raw))
    except (OSError,ValueError,TypeError):return None

def atomic_write(path,value):
    raw=json.dumps(schema.validate_crash(value),ensure_ascii=True,separators=(',',':')).encode('ascii')
    if len(raw)>MAX_CHECKPOINT:raise ValueError('Checkpoint too large')
    temporary=path.with_suffix('.tmp')
    with temporary.open('wb') as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    temporary.replace(path)

def acquire(path):
    f=path.open('a+b')
    try:
        if os.name=='nt':
            import msvcrt
            if path.stat().st_size==0:f.write(b'\0');f.flush()
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        return f
    except OSError:
        f.close();return None

class CrashJournal:
    def __init__(self,directory,telemetry,interval=15):
        self.directory=Path(directory)
        self.active=self.directory/'session-active.json'
        self.previous=self.directory/'previous-unclean.json'
        self.telemetry=telemetry
        self.stop=threading.Event()
        self.thread=None
        self.lock=None
        self.available=False
        try:
            self.directory.mkdir(parents=True,exist_ok=True)
            self.lock=acquire(self.directory/'session.lock')
            if self.lock is None:return
            old=load(self.active)
            if old is not None:atomic_write(self.previous,old)
            self.checkpoint()
            self.available=True
            self.thread=threading.Thread(target=self._loop,args=(interval,),daemon=True,name='SEC-Checkpoint')
            self.thread.start()
        except (OSError,ValueError):
            if self.lock is not None:self.lock.close();self.lock=None

    def checkpoint(self,exc=None):
        data=self.telemetry.snapshot()
        kind=type(exc).__name__ if exc is not None else None
        if kind is not None and kind not in schema.ERROR_TYPES:kind='OtherError'
        atomic_write(self.active,{'reason':'unclean_exit' if exc is None else 'uncaught_exception',
            'exception':kind,'errors':data['errors.json'],'playback':data['playback.json']})

    def _loop(self,interval):
        while not self.stop.wait(interval):
            try:self.checkpoint()
            except (OSError,ValueError):pass

    def recovered(self):
        return load(self.previous) if self.available else None

    def discard(self):
        if not self.available:return False
        try:self.previous.unlink(missing_ok=True);return True
        except OSError:return False

    def finish(self,*,clean,exc=None):
        if self.lock is None:return
        self.stop.set()
        if self.thread is not None:self.thread.join()
        try:
            if clean:self.active.unlink(missing_ok=True)
            else:self.checkpoint(exc)
        except (OSError,ValueError):pass
        finally:
            self.available=False
            self.lock.close();self.lock=None
