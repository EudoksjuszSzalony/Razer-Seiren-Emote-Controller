"""Studio entrypoint for source, frozen preview and future stable packaging."""
import multiprocessing
import sys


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
    return studio_main()


if __name__ == "__main__":
    raise SystemExit(main())
