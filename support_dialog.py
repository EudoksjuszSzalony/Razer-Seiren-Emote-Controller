"""Launch a single SEC report window in its own GUI process (no second HID client)."""
import subprocess
import threading
import sys
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import seiren_support as support
import support_ipc

def show_support(app):
    # A menu is not an additional dialog; Report a bug opens the single editor.
    menu=tk.Menu(app.root,tearoff=False)
    menu.add_command(label='Report a bug',command=lambda:launch_report(app))
    if app.crash_journal.recovered() is not None:
        menu.add_command(label='Discard previous session diagnostics',command=lambda:discard_recovery(app))
    menu.add_separator()
    menu.add_command(label='Check for updates',command=lambda:app.updates.check(manual=True))
    menu.add_command(label=('✓ ' if app.config['update_check'] else '')+'Check for updates at startup',command=lambda:app.updates.toggle('update_check'))
    menu.add_command(label=('✓ ' if app.config['update_install_exit'] else '')+'Download and install updates on exit',command=lambda:app.updates.toggle('update_install_exit'))
    menu.add_command(label=('✓ ' if app.config['update_restart'] else '')+'Restart after automatic update',command=lambda:app.updates.toggle('update_restart'))
    menu.add_separator()
    for label,name in [('Ask a question / suggest a feature','community'),('Community discussions','discussions'),('Documentation','docs')]:
        menu.add_command(label=label,command=lambda n=name:support.open_link(n))
    try: menu.tk_popup(app.root.winfo_pointerx(),app.root.winfo_pointery())
    finally: menu.grab_release()

def discard_recovery(app):
    if messagebox.askyesno('Help & Support','Delete the saved previous-session diagnostics?',parent=app.root):
        if not app.crash_journal.discard():messagebox.showwarning('Help & Support','Could not delete diagnostics.',parent=app.root)

def launch_report(app):
    existing=getattr(app,'_support_process',None)
    if existing is not None and existing.poll() is None:return
    snapshot=support.diagnostic_snapshot(backend=app.backend.get(),connected=app.device is not None,
        playing=bool(app.current_frames and app.scheduled is not None))
    command=[sys.executable]
    if not getattr(sys,'frozen',False): command.append(str(Path(__file__).with_name('seiren_emote_gui.py')))
    command+=['--support-report-stdin']
    try:
        payload=support_ipc.encode(snapshot,app.telemetry.snapshot(),app.crash_journal.recovered())
        process=subprocess.Popen(command,stdin=subprocess.PIPE)
        app._support_process=process
        def deliver():
            try:
                with process.stdin as pipe:pipe.write(payload)
            except OSError:pass
        threading.Thread(target=deliver,daemon=True,name='SEC-SupportSnapshot').start()
    except (OSError,ValueError):
        messagebox.showerror('Report a bug','Could not open the support window.',parent=app.root)
