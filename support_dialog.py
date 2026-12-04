"""Launch a single SEC report window in its own GUI process (no second HID client)."""
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import seiren_support as support

def show_support(app):
    # A menu is not an additional dialog; Report a bug opens the single editor.
    menu=tk.Menu(app.root,tearoff=False)
    menu.add_command(label='Report a bug',command=lambda:launch_report(app))
    for label,name in [('Ask a question / suggest a feature','community'),('Community discussions','discussions'),('Documentation','docs')]:
        menu.add_command(label=label,command=lambda n=name:support.open_link(n))
    try: menu.tk_popup(app.root.winfo_pointerx(),app.root.winfo_pointery())
    finally: menu.grab_release()

def launch_report(app):
    existing=getattr(app,'_support_process',None)
    if existing is not None and existing.poll() is None:return
    snapshot=support.diagnostic_snapshot(backend=app.backend.get(),connected=app.device is not None,
        playing=bool(app.current_frames and app.scheduled is not None))
    command=[sys.executable]
    if not getattr(sys,'frozen',False): command.append(str(Path(__file__).with_name('seiren_emote_gui.py')))
    command+=['--support-report',snapshot['backend'],str(int(snapshot['connected'])),str(int(snapshot['playing']))]
    try: app._support_process=subprocess.Popen(command)
    except OSError:messagebox.showerror('Report a bug','Could not open the support window.',parent=app.root)
