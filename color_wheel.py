"""Shared HSV color wheel. Pure color conversions are usable without a display."""
import colorsys
import math
import re

def normalize_hex(value):
    value=value.strip().lower().removeprefix("#")
    if not re.fullmatch(r"[0-9a-f]{6}",value):
        raise ValueError("Invalid RGB hex")
    return "#"+value

def to_hex(h,s,v):
    return "#%02x%02x%02x"%tuple(round(c*255) for c in colorsys.hsv_to_rgb(h%1,max(0,min(1,s)),max(0,min(1,v))))

def from_hex(value):
    value=normalize_hex(value)
    return colorsys.rgb_to_hsv(*(c/255 for c in bytes.fromhex(value[1:])))

def wheel_hs(dx,dy,radius):
    return (math.atan2(-dy,dx)/math.tau)%1,min(1,math.hypot(dx,dy)/radius)

def wheel_xy(h,s,radius):
    return radius*s*math.cos(h*math.tau),-radius*s*math.sin(h*math.tau)

def display_family(families):
    """Use a locally installed typeface, never an embedded/redistributed font."""
    return next((f for f in families if f.casefold() in ("nulshock","nulshock bd","nulshock bold")),"TkDefaultFont")

def stroke_points(start,end,step):
    """Sample all intermediate keys during a quick drag."""
    x,y=start;dx=end[0]-x;dy=end[1]-y
    n=max(1,math.ceil(math.hypot(dx,dy)/max(1,step)))
    return [(x+dx*i/n,y+dy*i/n) for i in range(1,n+1)]

def wheel_pixels(size,bg):
    """Binary PPM; hue around the disc, saturation from center to edge."""
    bg=bytes.fromhex(normalize_hex(bg)[1:]);r=(size-4)/2;c=(size-1)/2
    data=bytearray()
    for y in range(size):
        for x in range(size):
            dx=x-c;dy=y-c
            if dx*dx+dy*dy>r*r:data.extend(bg)
            else:
                h,s=wheel_hs(dx,dy,r)
                data.extend(round(z*255) for z in colorsys.hsv_to_rgb(h,s,1))
    return f"P6\n{size} {size}\n255\n".encode()+data

def choose_color(parent,initial,*,tr=lambda t:t,theme=None,family="TkDefaultFont"):
    """Return an RGB hex string on confirmation; None on cancellation."""
    import tkinter as tk
    from tkinter import ttk
    theme=theme or {}
    bg=theme.get("bg","#181b24");panel=theme.get("panel","#252a37")
    fg=theme.get("fg","#f5f6fa");muted=theme.get("muted","#aeb6c8");accent=theme.get("accent","#8957ff")
    h,s,v=from_hex(initial)
    state=[h,s,v];result=[None];busy=False;size=256;r=(size-4)/2;center=(size-1)/2
    win=tk.Toplevel(parent);win.title(tr("Rueda de color"));win.configure(bg=bg)
    win.transient(parent);win.resizable(False,False)
    old_grab=parent.grab_current();old_focus=parent.focus_get()
    body=tk.Frame(win,bg=bg,padx=18,pady=16);body.pack(fill="both",expand=True)
    tk.Label(body,text=tr("Rueda de color"),font=(family,15,"bold"),bg=bg,fg=fg).pack(anchor="w",pady=(0,10))
    row=tk.Frame(body,bg=bg);row.pack(fill="both")
    canvas=tk.Canvas(row,width=size,height=size,bg=bg,highlightthickness=0,cursor="crosshair")
    canvas.pack(side="left",padx=(0,18))
    picture=tk.PhotoImage(master=win,data=wheel_pixels(size,bg),format="PPM")
    canvas.create_image(0,0,image=picture,anchor="nw");canvas.wheel_image=picture
    marker=canvas.create_oval(0,0,0,0,outline="#ffffff",width=3)
    border=canvas.create_oval(0,0,0,0,outline="#202020",width=1)
    side=tk.Frame(row,bg=bg);side.pack(side="left",fill="both",expand=True)
    def title(p,t):return tk.Label(p,text=tr(t),bg=bg,fg=muted,anchor="w")
    swatches=tk.Frame(side,bg=bg);swatches.pack(fill="x")
    for col,label,clr in ((0,"Anterior",initial),(1,"Nuevo",initial)):
        title(swatches,label).grid(row=0,column=col,sticky="w",padx=3)
        box=tk.Frame(swatches,bg=clr,height=37,width=94,highlightthickness=1,highlightbackground=muted)
        box.grid(row=1,column=col,padx=3,pady=(3,10),sticky="ew")
        if col==1:new_box=box
    value=tk.DoubleVar(win,value=v*100);hexvar=tk.StringVar(win,value=normalize_hex(initial))
    title(side,"Valor").pack(anchor="w")
    scale=tk.Scale(side,from_=0,to=100,orient="horizontal",variable=value,
                  bg=panel,fg=fg,troughcolor=bg,activebackground=accent,highlightthickness=0,length=194)
    scale.pack(fill="x",pady=(0,9))
    title(side,"Código HEX").pack(anchor="w")
    entry=tk.Entry(side,textvariable=hexvar,bg=panel,fg=fg,insertbackground=fg,relief="flat",font=("TkFixedFont",13),width=13)
    entry.pack(fill="x",ipady=5,pady=(3,8))
    rgbvars=[tk.StringVar(win) for _ in range(3)]
    rgbrow=tk.Frame(side,bg=bg);rgbrow.pack(fill="x")
    for i,(name,var) in enumerate(zip("RGB",rgbvars)):
        tk.Label(rgbrow,text=name,bg=bg,fg=muted).grid(row=0,column=i)
        ent=tk.Entry(rgbrow,textvariable=var,bg=panel,fg=fg,insertbackground=fg,relief="flat",width=5,justify="center")
        ent.grid(row=1,column=i,padx=3,ipady=4)
        ent.bind("<Return>",lambda e:rgb_commit())
        ent.bind("<FocusOut>",lambda e:rgb_commit())
    status=tk.StringVar(win,value="")
    tk.Label(side,textvariable=status,bg=bg,fg=muted,wraplength=196,justify="left").pack(anchor="w",pady=4)
    def sync(fields=True):
        nonlocal busy
        busy=True
        try:
            h,s,v=state;dx,dy=wheel_xy(h,s,r);x=center+dx;y=center+dy
            canvas.coords(marker,x-7,y-7,x+7,y+7);canvas.coords(border,x-8,y-8,x+8,y+8)
            code=to_hex(*state);new_box.config(bg=code)
            if fields:
                hexvar.set(code)
                for var,ch in zip(rgbvars,bytes.fromhex(code[1:])):var.set(str(ch))
                value.set(v*100)
            status.set("")
        finally:busy=False
    def hex_commit():
        if busy:return True
        try:
            code=normalize_hex(hexvar.get())
            if code!=to_hex(*state):state[:]=from_hex(code)
        except ValueError:status.set(tr("Color inválido"));return False
        sync();return True
    def rgb_commit():
        if busy:return True
        try:
            values=[int(var.get()) for var in rgbvars]
            if not all(0<=c<=255 for c in values):raise ValueError
            code="#%02x%02x%02x"%tuple(values)
            if code!=to_hex(*state):state[:]=from_hex(code)
        except ValueError:status.set(tr("Color inválido"));return False
        sync();return True
    def pointer(event):
        state[:2]=wheel_hs(event.x-center,event.y-center,r);sync()
    def brightness(_):
        nonlocal busy
        if busy:return
        state[2]=value.get()/100
        # Keep hue/saturation when the value is zero.
        busy=True
        try:
            code=to_hex(*state);new_box.config(bg=code);hexvar.set(code)
            for var,ch in zip(rgbvars,bytes.fromhex(code[1:])):var.set(str(ch))
            status.set("")
        finally:busy=False
    canvas.bind("<Button-1>",pointer);canvas.bind("<B1-Motion>",pointer)
    scale.config(command=brightness)
    entry.bind("<Return>",lambda e:hex_commit())
    entry.bind("<FocusOut>",lambda e:hex_commit())
    palette=tk.Frame(body,bg=bg);palette.pack(fill="x",pady=(12,0))
    def pick(code):state[:]=from_hex(code);sync()
    for code in ("#ff0000","#ff8200","#ffff00","#38ff00","#00ffd4","#00a4ff","#643aff","#ff00b0","#ffffff","#808080","#000000"):
        tk.Button(palette,bg=code,activebackground=code,relief="flat",width=3,height=1,
                  command=lambda c=code:pick(c)).pack(side="left",expand=True,fill="x",padx=2)
    footer=tk.Frame(body,bg=bg);footer.pack(fill="x",pady=(14,0))
    def confirm():
        # FocusOut may already have updated the draft; don't accept invalid input.
        code=to_hex(*state)
        if hexvar.get().lower()!=code:
            if not hex_commit():return
        elif [var.get() for var in rgbvars]!=[str(x) for x in bytes.fromhex(code[1:])]:
            if not rgb_commit():return
        if status.get():return
        result[0]=to_hex(*state);win.destroy()
    ttk.Button(footer,text=tr("Cancelar"),command=win.destroy).pack(side="right",padx=(7,0))
    ttk.Button(footer,text=tr("Guardar"),command=confirm).pack(side="right")
    win.bind("<Escape>",lambda e:win.destroy())
    sync();win.update_idletasks()
    win.geometry("+%d+%d"%(max(0,parent.winfo_rootx()+(parent.winfo_width()-win.winfo_reqwidth())//2),max(0,parent.winfo_rooty()+(parent.winfo_height()-win.winfo_reqheight())//2)))
    win.grab_set();entry.focus_set();parent.wait_window(win)
    if old_grab is not None and old_grab.winfo_exists():old_grab.grab_set()
    if old_focus is not None and old_focus.winfo_exists():old_focus.focus_set()
    return result[0]
