"""Private inherited pipe for a bounded, allowlisted support snapshot."""
import json
import os
import sys
import sec_telemetry_schema as schema

MAX_IPC=48_000

def validate(data):
    if not isinstance(data,dict) or set(data) not in ({'application','telemetry'},{'application','telemetry','crash'}):raise ValueError('Invalid support snapshot')
    app=data['application']
    if not isinstance(app,dict) or set(app)!={'backend','connected','playing'} or app['backend'] not in ('hid','openrgb','unknown') or type(app['connected']) is not bool or type(app['playing']) is not bool:
        raise ValueError('Invalid application snapshot')
    schema.validate_telemetry(data['telemetry'])
    if 'crash' in data:schema.validate_crash(data['crash'])
    return data

def encode(app,telemetry,crash=None):
    payload={'application':app,'telemetry':telemetry}
    if crash is not None:payload['crash']=crash
    data=json.dumps(validate(payload),ensure_ascii=True,separators=(',',':')).encode('ascii')
    if len(data)>MAX_IPC:raise ValueError('Snapshot too large')
    return data

def read(stream):
    raw=stream.read(MAX_IPC+1)
    if not raw or len(raw)>MAX_IPC:raise ValueError('Invalid snapshot length')
    return validate(json.loads(raw))

def read_stdin():
    if sys.stdin is not None:
        if sys.stdin.isatty():raise ValueError('Expected inherited pipe')
        return read(sys.stdin.buffer)
    # PyInstaller --windowed sets sys.stdin=None. Windows still supplies
    # a redirected STD_INPUT_HANDLE from the parent's Popen(stdin=PIPE).
    if os.name!='nt':raise ValueError('Missing support pipe')
    import ctypes
    from ctypes import wintypes
    import msvcrt
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetStdHandle.argtypes=[wintypes.DWORD]
    kernel.GetStdHandle.restype=wintypes.HANDLE
    kernel.GetFileType.argtypes=[wintypes.HANDLE]
    kernel.GetFileType.restype=wintypes.DWORD
    handle=kernel.GetStdHandle(wintypes.DWORD(-10 & 0xffffffff))
    if not handle or handle==ctypes.c_void_p(-1).value or kernel.GetFileType(handle)!=3:
        raise ValueError('Missing redirected support pipe')
    fd=msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
    with os.fdopen(fd,'rb') as stream:return read(stream)
