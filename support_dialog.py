"""Tk support dialogs. No automatic uploads or HID operations."""
import json
import tkinter as tk
from tkinter import filedialog,messagebox
from pathlib import Path
import seiren_support as support

BG='#181b1e'
SURFACE='#292d30'
FG='#edf0ee'
GREEN='#51d037'

def window(parent,title,size):
    w=tk.Toplevel(parent)
    w.title(title);w.geometry(size);w.configure(bg=BG);w.transient(parent)
    return w

def label(parent,text,**kw):
    return tk.Label(parent,text=text,bg=BG,fg=FG,anchor='w',justify='left',**kw)

def button(parent,text,command,**kw):
    return tk.Button(parent,text=text,command=command,bg=SURFACE,fg=FG,**kw)

def browser(parent,name):
    try:
        if not support.open_link(name): raise RuntimeError()
    except Exception:
        messagebox.showwarning('Help & Support','Could not open the browser.',parent=parent)

def show_support(app):
    w=window(app.root,'Help & Support','560x400')
    body=tk.Frame(w,bg=BG,padx=18,pady=16);body.pack(fill='both',expand=True)
    label(body,'HELP & SUPPORT',font=('Segoe UI',16,'bold')).pack(fill='x',pady=(0,12))
    for title,desc,action in [
        ('Report a bug','Create an encrypted private diagnostic report.',lambda:report_dialog(app,w)),
        ('Ask a question / suggest a feature','Submit a moderated guest post without a GitHub account.',lambda:browser(w,'community')),
        ('Community discussions','Read public questions and ideas on GitHub.',lambda:browser(w,'discussions')),
        ('Documentation','Open the existing Quick Start guide.',lambda:browser(w,'docs')),
    ]:
        button(body,title,action).pack(fill='x',pady=(4,0))
        label(body,desc,wraplength=500).pack(fill='x',pady=(2,6))
    label(body,'No diagnostic information is uploaded automatically.',wraplength=500).pack(fill='x',pady=8)

def report_dialog(app,parent):
    w=window(parent,'Report a bug','660x570')
    w.minsize(510,480)
    body=tk.Frame(w,bg=BG,padx=16,pady=14);body.pack(fill='both',expand=True)
    label(body,'Private diagnostic report',font=('Segoe UI',15,'bold')).pack(fill='x')
    label(body,'Describe the problem. Do not include passwords, tokens or personal data in the text.',wraplength=600).pack(fill='x',pady=6)
    label(body,'Title').pack(fill='x')
    title=tk.Entry(body);title.pack(fill='x',pady=(0,8))
    label(body,'Description / steps to reproduce').pack(fill='x')
    desc=tk.Text(body,height=8,wrap='word',bg=SURFACE,fg=FG,insertbackground=FG)
    desc.pack(fill='both',expand=True,pady=(0,8))
    label(body,'Contact email (optional)').pack(fill='x')
    email=tk.Entry(body);email.pack(fill='x',pady=(0,8))
    system=tk.BooleanVar(master=w,value=False);device=tk.BooleanVar(master=w,value=False)
    for text,var in [('Include OS, architecture and Python version',system),('Include backend, connection and playback state',device)]:
        tk.Checkbutton(body,text=text,variable=var,bg=BG,fg=FG,selectcolor=BG,activebackground=BG,activeforeground=FG).pack(anchor='w')
    def review():
        try:
            snapshot=None
            if device.get():
                snapshot=support.diagnostic_snapshot(backend=app.backend.get(),connected=app.device is not None,playing=bool(app.current_frames and app.scheduled is not None))
            report=support.build_report(title.get(),desc.get('1.0','end-1c'),email.get(),include_system=system.get(),snapshot=snapshot)
        except (ValueError,TypeError):
            messagebox.showwarning('Report a bug','Title and description are required. Title: 160 characters; complete description: 8000; email: 254.',parent=w);return
        preview_dialog(w,report)
    button(body,'Review report',review).pack(fill='x',pady=(12,0))

def preview_dialog(parent,report):
    w=window(parent,'Review exact diagnostic data','690x520')
    w.minsize(500,400)
    body=tk.Frame(w,bg=BG,padx=16,pady=14);body.pack(fill='both',expand=True)
    label(body,'Review exactly what will be encrypted',font=('Segoe UI',14,'bold')).pack(fill='x',pady=(0,8))
    text=tk.Text(body,wrap='word',bg=SURFACE,fg=FG)
    text.pack(fill='both',expand=True)
    text.insert('1.0',json.dumps(report,indent=2,ensure_ascii=True));text.configure(state='disabled')
    consent=tk.BooleanVar(master=w,value=False)
    tk.Checkbutton(body,text='I have reviewed these fields and want to export an encrypted report.',variable=consent,bg=BG,fg=FG,selectcolor=BG,activebackground=BG,activeforeground=FG,wraplength=610,justify='left').pack(anchor='w',pady=8)
    def export():
        if not consent.get():return
        if not support.PUBLIC_KEY.is_file():
            messagebox.showerror('Report a bug','Support public key is missing in this development build. No data was exported.',parent=w);return
        path=filedialog.asksaveasfilename(parent=w,title='Save encrypted report',initialfile='seiren-report.usm.json',filetypes=[('Encrypted USM report','*.usm.json')],defaultextension='.usm.json')
        if not path:return
        try:
            ref=support.export_report(report,Path(path))
        except FileExistsError:
            messagebox.showwarning('Report a bug','Choose a new file name; existing reports are not overwritten.',parent=w);return
        except Exception:
            messagebox.showerror('Report a bug','Encryption or saving failed. No upload was attempted.',parent=w);return
        export_btn.configure(state='disabled')
        if messagebox.askyesno('Encrypted report saved','Reference: '+ref+'\n\nOpen the upload page? Select the saved file and complete Turnstile in your browser. Keep this file if you need to retry.',parent=w):
            browser(w,'report')
    export_btn=button(body,'Encrypt and save report',export,state='disabled')
    export_btn.pack(fill='x')
    consent.trace_add('write',lambda *_:export_btn.configure(state='normal' if consent.get() else 'disabled'))
