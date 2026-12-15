"""Studio entrypoint for source, frozen preview and future stable packaging."""
import multiprocessing
import os
import sys
from contextlib import redirect_stdout, redirect_stderr


def main():
    multiprocessing.freeze_support()
    # Support report uses the same private IPC and editor, without opening HID.
    if "--support-report-stdin" in sys.argv[1:]:
        from sec_update_ui import app_mutex
        mutex = app_mutex()
        from support_ipc import read_stdin
        from support_native import run
        data = read_stdin()
        run(data["application"], data["telemetry"], data.get("crash"))
        return 0
    from sec_update_ui import app_mutex
    mutex = app_mutex()
    from sec2.app import main as studio_main
    # Frozen Windows GUI executables have no console streams. Preserve the
    # actual smoke assertion and traceback for CI instead of just exit code 5.
    log_path = os.environ.get("SEC2_SMOKE_LOG")
    if "--smoke" in sys.argv[1:] and log_path:
        with open(log_path, "w", encoding="utf-8", buffering=1) as log:
            with redirect_stdout(log), redirect_stderr(log):
                try:
                    return studio_main()
                except BaseException:
                    import traceback
                    traceback.print_exc()
                    raise
    return studio_main()


if __name__ == "__main__":
    raise SystemExit(main())
