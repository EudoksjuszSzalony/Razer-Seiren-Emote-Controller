"""Development-only entry point for the SEC 2.0 Qt Quick interface.

The shipped SEC 1.2.1 still starts via seiren_emote_gui.py.
"""
from sec2.app import main

if __name__ == "__main__":
    raise SystemExit(main())
