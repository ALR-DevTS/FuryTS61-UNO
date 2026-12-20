"""Opt-in, bounded, in-memory diagnostic console. No key or media contents."""
from collections import deque, Counter
import threading
import time
import sys

_events=deque(maxlen=600)
_lock=threading.Lock()
_enabled=False
_stdout=False
_totals=Counter()
_recent=deque(maxlen=8192)

def enable(stdout=False):
    global _enabled,_stdout
    _enabled=True
    _stdout=_stdout or stdout

def record(operation):
    if not _enabled:return
    line=time.strftime("%H:%M:%S")+"  "+operation
    with _lock:
        _events.append(line)
    if _stdout and sys.stdout is not None:
        try: print(line,flush=True)
        except (OSError,ValueError): pass

def command_kind(body):
    """Strict runtime allowlist: only exact known request shapes, never DFU."""
    if len(body)==3 and body[0]==0x85:
        op,v=body[1:]
        if (op==1 and v==0) or (op==2 and v in (0,1)) or (op==3 and 1<=v<=20):
            return f"85 {op:02X}"
    if body[:4]==b"\x86TS\x02" and len(body)>=5:
        op=body[4]
        if op in (0,1,3,4) and len(body)==5:return f"86 / {op:02X}"
        if op==2 and len(body)>=7:
            start,n=body[5:7]
            if 1<=n<=19 and start+n<=116 and len(body)==7+3*n:return "86 / 02"
    return None

def count(kind):
    now=time.monotonic()
    with _lock:
        _totals[kind]+=1;_recent.append((now,kind))
        while _recent and _recent[0][0]<now-1:_recent.popleft()

def reject():
    count("BLOCKED")
    record("ALERT · HID command outside allowlist · BLOCKED before USB")
    raise ValueError("HID command outside allowlist")

def hid_tx(body):
    kind=command_kind(body)
    if kind is None:reject()
    count(kind)
    if body[:1]==b"\x85":
        record(f"HID TX 85 {body[1]:02X} · 65 bytes")
    else:record(f"HID TX 86 54 53 02 {body[4]:02X} · 65 bytes")

def statistics():
    with _lock:
        now=time.monotonic()
        while _recent and _recent[0][0]<now-1:_recent.popleft()
        return dict(_totals),dict(Counter(k for _,k in _recent))

def summary():
    total,rate=statistics()
    fields=[f"{k}: {v} ({rate.get(k,0)}/s)" for k,v in sorted(total.items())]
    return "  |  ".join(fields) or "—"

def snapshot():
    with _lock:return "\n".join(_events)

def clear():
    with _lock:_events.clear();_totals.clear();_recent.clear()

def open_console(root):
    import tkinter as tk
    from i18n import tr
    enable()
    existing=getattr(root,"_diagnostic_console",None)
    if existing is not None and existing.winfo_exists():existing.lift();return
    win=root._diagnostic_console=tk.Toplevel(root)
    win.title(tr("Consola de diagnóstico"));win.geometry("800x570")
    win.configure(bg="#10131a")
    tk.Label(win,bg="#10131a",fg="#a5b4fc",text=tr("Solo lectura. No se registran teclas, contraseñas ni canciones."),wraplength=740).pack(padx=10,pady=8)
    table=tk.Frame(win,bg="#10131a");table.pack(fill="x",padx=10,pady=4)
    for col,name in enumerate(("Comando","Acumulado","Por segundo")):
        tk.Label(table,text=tr(name),bg="#242b3b",fg="#e2e8ff",font=("TkDefaultFont",10,"bold"),anchor="w").grid(row=0,column=col,sticky="ew",padx=1)
        table.columnconfigure(col,weight=1)
    rows={}
    for row,kind in enumerate(("85 01","85 02","85 03","86 / 00","86 / 01","86 / 02","86 / 03","86 / 04","BLOCKED"),1):
        tk.Label(table,text=kind,bg="#10131a",fg="#a5b4fc",anchor="w").grid(row=row,column=0,sticky="ew")
        cells=[]
        for col in (1,2):
            cell=tk.Label(table,text="0",bg="#10131a",fg="#a5b4fc",anchor="w");cell.grid(row=row,column=col,sticky="ew");cells.append(cell)
        rows[kind]=cells
    display=tk.Text(win,bg="#090c12",fg="#92e6be",font=("TkFixedFont",10),wrap="none",state="disabled")
    display.pack(fill="both",expand=True,padx=10,pady=5)
    tk.Button(win,text=tr("Limpiar"),command=clear).pack(anchor="e",padx=10,pady=7)
    last=None
    def poll():
        nonlocal last
        if not win.winfo_exists():return
        totals,rate=statistics()
        for kind,(total_cell,rate_cell) in rows.items():
            fg="#ff7777" if kind=="BLOCKED" and totals.get(kind) else "#a5b4fc"
            total_cell.configure(text=str(totals.get(kind,0)),fg=fg);rate_cell.configure(text=str(rate.get(kind,0)),fg=fg)
        current=snapshot()
        if last!=current:
            display.configure(state="normal");display.delete("1.0","end");display.insert("end",current);display.configure(state="disabled");display.see("end");last=current
        win.after(180,poll)
    poll()
