"""Bounded in-memory SEC diagnostics; never store raw messages, paths or frames."""
import threading
import time
from collections import deque
import sec_telemetry_schema as schema

class SessionTelemetry:
    def __init__(self,clock=time.monotonic):
        self._clock=clock
        self._started=clock()
        self._lock=threading.Lock()
        self._events=deque(maxlen=schema.MAX_EVENTS)
        self._errors=deque(maxlen=schema.MAX_ERRORS)
        self._dropped=0
        self._errors_dropped=0
        self._counts=dict.fromkeys(schema.COUNTERS,0)
        self.record('startup')

    def _time(self):
        return min(schema.MAX_NUMBER,max(0,int((self._clock()-self._started)*1000)))

    def record(self,code,exc=None):
        if code not in schema.EVENT_CODES:return
        error=None
        if code in schema.ERROR_CODES:
            kind=type(exc).__name__ if isinstance(exc,BaseException) else None
            error=kind if kind in schema.ERROR_TYPES else 'OtherError'
        with self._lock:
            event={'at_ms':self._time(),'code':code,'error':error}
            if len(self._events)==self._events.maxlen:
                self._dropped=min(schema.MAX_NUMBER,self._dropped+1)
            self._events.append(event)
            if error is not None:
                if len(self._errors)==self._errors.maxlen:
                    self._errors_dropped=min(schema.MAX_NUMBER,self._errors_dropped+1)
                self._errors.append(event)

    def count(self,key,amount=1):
        if key not in self._counts or type(amount) is not int or amount < 0:return
        with self._lock:
            self._counts[key]=min(schema.MAX_NUMBER,self._counts[key]+amount)

    def snapshot(self):
        with self._lock:
            uptime=self._time()
            return {'events.json':{'uptime_ms':uptime,'dropped':self._dropped,'items':[dict(e) for e in self._events]},
                'errors.json':{'uptime_ms':uptime,'dropped':self._errors_dropped,'items':[dict(e) for e in self._errors]},
                'playback.json':dict(self._counts)}
