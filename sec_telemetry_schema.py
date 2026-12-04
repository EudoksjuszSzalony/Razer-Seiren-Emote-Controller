"""Shared SEC/USM diagnostics contract. Only fixed event codes and bounded numbers."""
EVENT_CODES=frozenset(('startup','connect_ok','connect_failed','backend_changed','usb_presence_error',
    'usb_unplugged','usb_reconnect_attempt','usb_reconnect_ok','usb_reconnect_failed','playback_started',
    'playback_stopped','media_decode_failed','frame_transfer_failed','tk_callback_error','tray_failed'))
ERROR_CODES=frozenset(('connect_failed','usb_presence_error','usb_reconnect_failed','media_decode_failed',
    'frame_transfer_failed','tk_callback_error','tray_failed'))
ERROR_TYPES=frozenset(('OSError','IOError','RuntimeError','ValueError','TypeError','TimeoutError',
    'PermissionError','FileNotFoundError','ConnectionError','ConnectionResetError','BrokenPipeError',
    'TclError','HIDException','HIDError','OtherError'))
COUNTERS=('frames_rendered','transfers_ok','transfer_failures','playback_starts','playback_stops')
MAX_EVENTS=100
MAX_ERRORS=50
MAX_NUMBER=2**53-1
TELEMETRY_FILES=frozenset(('events.json','errors.json','playback.json'))

def number(value):
    return type(value) is int and 0<=value<=MAX_NUMBER

def validate_history(value,*,errors=False):
    if not isinstance(value,dict) or set(value)!={'uptime_ms','dropped','items'}:
        raise ValueError('Invalid event history')
    if not number(value['uptime_ms']) or not number(value['dropped']) or not isinstance(value['items'],list) or len(value['items'])>(MAX_ERRORS if errors else MAX_EVENTS):
        raise ValueError('Invalid event limits')
    previous=-1
    for item in value['items']:
        if not isinstance(item,dict) or set(item)!={'at_ms','code','error'}:
            raise ValueError('Invalid event fields')
        code=item['code'];error=item['error'];at=item['at_ms']
        if not isinstance(code,str) or code not in (ERROR_CODES if errors else EVENT_CODES):
            raise ValueError('Unknown event code')
        if not number(at) or not previous<=at<=value['uptime_ms']:
            raise ValueError('Invalid event time')
        if code in ERROR_CODES:
            if not isinstance(error,str) or error not in ERROR_TYPES: raise ValueError('Invalid error type')
        elif error is not None: raise ValueError('Unexpected error type')
        previous=at
    return value

def validate_telemetry(files):
    if not isinstance(files,dict) or set(files)!=TELEMETRY_FILES: raise ValueError('Incomplete telemetry')
    events=validate_history(files['events.json'])
    errors=validate_history(files['errors.json'],errors=True)
    playback=files['playback.json']
    if not isinstance(playback,dict) or set(playback)!=set(COUNTERS) or not all(number(v) for v in playback.values()):
        raise ValueError('Invalid playback counters')
    if events['uptime_ms']!=errors['uptime_ms']: raise ValueError('Inconsistent diagnostic snapshot')
    return files


CRASH_FILE='crash.json'

def validate_crash(value):
    """Previous session checkpoint: not proof of a software crash."""
    if not isinstance(value,dict) or set(value)!={'reason','exception','errors','playback'}:
        raise ValueError('Invalid crash checkpoint')
    reason=value['reason'];error=value['exception']
    if reason not in ('unclean_exit','uncaught_exception'):
        raise ValueError('Invalid termination reason')
    if reason=='unclean_exit':
        if error is not None:raise ValueError('Unexpected exception')
    elif not isinstance(error,str) or error not in ERROR_TYPES:
        raise ValueError('Invalid termination exception')
    validate_history(value['errors'],errors=True)
    counters=value['playback']
    if not isinstance(counters,dict) or set(counters)!=set(COUNTERS) or not all(number(v) for v in counters.values()):
        raise ValueError('Invalid previous playback counters')
    return value
