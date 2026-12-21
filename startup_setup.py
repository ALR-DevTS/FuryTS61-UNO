"""First-run notice, appearance preferences and non-invasive device detection."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import i18n
import hardware_setup as hw
try:
    import fury_assistent
except ImportError:
    fury_assistent = None  # Older distribution packages may omit the optional helper.

NOTICE_VERSION=3
RISK_TITLE="Aviso de riesgo"
RISK_LEAD="Este proyecto es EXPERIMENTAL y no oficial. No tiene relación con FuryCube."
RISK_BULLETS=(
    "No me hago responsable de ningún daño a tu teclado, incluido dejarlo inutilizable.",
    "No está garantizado que funcione en todos los FuryCube TS61. Compruébalo antes con lsusb | grep 0603:0061.",
    "Úsalo bajo tu propio riesgo. Con el firmware original solo funcionan los efectos nativos; el RGB por tecla requiere modificar el firmware.",
    "Haz un respaldo de tu firmware original antes de cualquier cambio y ten un teclado de repuesto a mano.",
)
RISK_EXTRA="La recuperación física no está verificada. La configuración no flashea el firmware. Windows 11 x64 fue probado en una unidad física; Windows 10 no está verificado. Los sonidos no requieren modificar el firmware."
def risk_text():
    return i18n.tr(RISK_LEAD)+"\n\n"+"\n\n".join("• "+i18n.tr(x) for x in RISK_BULLETS)+"\n\n"+i18n.tr(RISK_EXTRA)
VARIANTS=("Blanco","Negro")
PRODUCT_FILES={"Blanco":"keyboard.png","Negro":"keyboard-black.png"}

def read_object(path):
    try:
        obj=json.loads(Path(path).read_text(encoding="utf-8"))
        return obj if isinstance(obj,dict) else {}
    except (OSError,ValueError):return {}

def state_path(config):return Path(config).with_name("welcome.json")

def atomic_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix="."+path.name+".",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(obj,f,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        try:os.unlink(tmp)
        except FileNotFoundError:pass

def appearance(config):
    state=read_object(state_path(config))
    variant=state.get("keyboard_color")
    return variant if variant in VARIANTS else VARIANTS[0]

def complete(config):
    state=read_object(state_path(config))
    return type(state.get("notice_version")) is int and state["notice_version"]==NOTICE_VERSION and state.get("completed") is True

def save_setup(config,language,theme,variant,themes,revision,**options):
    if language not in i18n.LANGUAGES or theme not in themes or variant not in VARIANTS:
        raise ValueError("Configuración inválida.")
    profile=read_object(config)
    # Existing RGB, map, FNF and macro settings are never reset by the wizard.
    profile.update(language=language,theme=theme,theme_revision=revision)
    atomic_json(config,profile)
    atomic_json(state_path(config),dict(notice_version=NOTICE_VERSION,completed=True,keyboard_color=variant,**{k:options.get(k) is True for k in ("gamer_allowed","calibration_pending")}))

def option(config,key):
    return read_object(state_path(config)).get(key) is True

def set_option(config,key,value):
    if key not in ("gamer_allowed","advanced","calibration_pending"):raise ValueError("Invalid setup option")
    state=read_object(state_path(config));state.pop("advanced",None);state[key]=bool(value);atomic_json(state_path(config),state)

def permissions_dialog(root,config,options):
    """Consent affects app behavior; privileged commands are copied, never run."""
    import tkinter as tk
    from i18n import tr
    win=tk.Toplevel(root);win.title(tr("Permisos de hardware"));win.geometry("800x660");win.configure(bg="#11131b");win.transient(root);win.grab_set()
    base=tk.Frame(win,padx=18,pady=12,bg="#11131b");base.pack(fill="both",expand=True)
    style=dict(bg="#11131b",fg="#e3e4ee",font=("TkDefaultFont",12))
    checkstyle=dict(**style,selectcolor="#282339",activebackground="#282339",activeforeground="#ffffff")
    btnstyle=dict(bg="#302749",fg="#ffffff",activebackground="#533c78",activeforeground="#ffffff",font=("TkDefaultFont",11),relief="flat",padx=8,pady=7)
    def paragraph(key):
        tk.Label(base,text=tr(key),wraplength=740,justify="left",anchor="w",**style).pack(fill="x",pady=5)
    paragraph("El asistente no instala permisos ni flashea firmware. Los comandos requieren tu autorización manual.")
    lighting=tk.BooleanVar(value=False);gamer=tk.BooleanVar(value=options["gamer_allowed"])
    calib=tk.BooleanVar(value=options["calibration_pending"])
    if sys.platform.startswith("linux"):
        paragraph("Regla 1: identifica el dispositivo HID USB. Regla 2: permite acceder solo a la interfaz RGB 02 del TS61 durante tu sesión.")
        tk.Checkbutton(base,text=tr("Permitir que la app controle la iluminación del TS61 (sin acceso a teclas)"),variable=lighting,**checkstyle).pack(anchor="w")
        paragraph("Regla 3 (opcional): permite leer las pulsaciones del TS61 para Gamer y sonidos. No se almacenan. Desactivarla en UNO no revoca reglas ya instaladas.")
    else:paragraph("Windows usa su controlador HID. No necesita reglas udev.")
    tk.Checkbutton(base,text=tr("Permitir entrada de teclas para Gamer y sonidos"),variable=gamer,**checkstyle).pack(anchor="w")
    tk.Checkbutton(base,text=tr("Calibrar al conectar un firmware compatible"),variable=calib,**checkstyle).pack(anchor="w")
    if sys.platform.startswith("linux"):
        paragraph("Copia las instrucciones, ejecútalas en tu terminal y reconecta el teclado. Para revocar Gamer, elimina su regla opcional y recarga udev.")
        paragraph("Si actualizas, revisa las reglas antiguas 70-furyrgb.rules y 70-furyrgb-ts61.rules; pueden conservar permisos Gamer.")
        def copy_commands(which):
            content=hw.commands(lighting.get() and which=="lighting",gamer.get() and which=="gamer")
            if content:root.clipboard_clear();root.clipboard_append(content);feedback.set(tr("Comandos copiados"))
        def revoke():
            root.clipboard_clear();root.clipboard_append("sudo rm -f /etc/udev/rules.d/71-furyts61-uno-gamer.rules\nsudo udevadm control --reload-rules")
            feedback.set(tr("Comandos copiados"))
        bar=tk.Frame(base,bg="#11131b");bar.pack(fill="x")
        tk.Button(bar,text=tr("Copiar regla RGB"),command=lambda:copy_commands("lighting"),**btnstyle).pack(side="left")
        tk.Button(bar,text=tr("Copiar regla Gamer"),command=lambda:copy_commands("gamer"),**btnstyle).pack(side="left",padx=6)
        tk.Button(bar,text=tr("Copiar revocación Gamer"),command=revoke,**btnstyle).pack(side="left",padx=6)
        feedback=tk.StringVar();tk.Label(base,textvariable=feedback,**style).pack(anchor="w")
    def accept():
        options.update(gamer_allowed=gamer.get(),calibration_pending=calib.get())
        win.destroy()
    tk.Button(base,text=tr("Guardar"),command=accept,**btnstyle).pack(side="bottom",anchor="e")
    root.wait_window(win)

def set_keyboard_color(config,variant):
    if variant not in VARIANTS:raise ValueError("Configuración inválida.")
    state=read_object(state_path(config))
    state["keyboard_color"]=variant
    atomic_json(state_path(config),state)

def reset(config):
    state=read_object(state_path(config));state["completed"]=False
    atomic_json(state_path(config),state)

def device_present(platform=None,sysfs=None,hid_module=None):
    """USB presence only, not a protocol/firmware compatibility test."""
    platform=platform or sys.platform
    try:
        if platform=="win32":
            if hid_module is None:import hid as hid_module
            return any(d.get("vendor_id")==0x0603 and d.get("product_id")==0x0061
                       for d in hid_module.enumerate(0x0603,0x0061))
        if platform.startswith("linux"):
            path=Path(sysfs) if sysfs is not None else Path("/sys/bus/usb/devices")
            if not path.is_dir():return None
            for dev in path.iterdir():
                try:
                    if (dev/"idVendor").read_text().strip().lower()=="0603" and (dev/"idProduct").read_text().strip().lower()=="0061":return True
                except OSError:continue
            return False
    except (ImportError,OSError,RuntimeError):return None
    return None

class Presence:
    def __init__(self,probe=device_present,interval=2):
        self.probe=probe;self.interval=interval;self.value=None;self.halt=threading.Event();self.thread=None
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.halt.clear()
        self.thread=threading.Thread(target=self._poll,daemon=True,name="UNO USB presence")
        self.thread.start()
    def _poll(self):
        while not self.halt.is_set():
            try:value=self.probe()
            except Exception:value=None
            if not self.halt.is_set():self.value=value
            self.halt.wait(self.interval)
    def stop(self):self.halt.set()

def product_image(assets,variant):
    from PIL import Image
    with Image.open(Path(assets)/PRODUCT_FILES.get(variant,PRODUCT_FILES["Blanco"])) as source:
        rgba=source.convert("RGBA")
        bounds=rgba.getchannel("A").getbbox()
        return rgba.crop(bounds) if bounds else rgba.copy()

def run_wizard(config,themes,default_theme,revision,language,theme,assets,demo=False,firmware_probe=None):
    """Display a separate Tk window; return False on Exit/decline."""
    import tkinter as tk
    from tkinter import ttk, messagebox, font as tkfont
    from ui_assets import register_fonts,ui_family
    from i18n import tr
    register_fonts()
    root=tk.Tk()
    root.title("FuryTS61 UNO"+(" · "+tr("Windows 11 x64: probado en hardware") if sys.platform=="win32" else ""))
    width=min(940,root.winfo_screenwidth()-40);height=min(680,root.winfo_screenheight()-70)
    width=max(700,width);height=max(500,height)
    root.geometry(f"{width}x{height}+{max(0,(root.winfo_screenwidth()-width)//2)}+{max(0,(root.winfo_screenheight()-height)//2)}")
    root.minsize(700,500);root.resizable(False,False)
    family=ui_family(tkfont.families(root))
    lang=language if language in i18n.LANGUAGES else "en"
    chosen=theme if theme in themes else default_theme
    variant=appearance(config)
    acknowledged=False;finished=False;animating=False;img_ref=None;status_label=None
    options={k:option(config,k) for k in ("gamer_allowed","calibration_pending")}
    report=hw.Report("demo" if demo else "unknown")
    checking=False
    def retry():
        nonlocal checking
        if demo or checking or firmware_probe is None:return
        checking=True
        def task():
            nonlocal report,checking
            try:report=firmware_probe()
            except Exception:report=hw.Report("unknown")
            finally:checking=False
        threading.Thread(target=task,daemon=True,name="Firmware probe").start()
    retry()
    presence=Presence()
    if not demo:presence.start()
    def text(parent,key,bg,fg,size=10,bold=False,**kw):
        return tk.Label(parent,text=tr(key),bg=bg,fg=fg,font=(family,size,"bold" if bold else "normal"),**kw)
    def button(parent,key,callback,bg,fg,**kw):
        return tk.Button(parent,text=tr(key),command=callback,bg=bg,fg=fg,activebackground=bg,activeforeground=fg,relief="flat",bd=0,padx=15,pady=9,cursor="hand2",font=(family,10,"bold"),**kw)
    def clear():
        for widget in root.winfo_children():widget.destroy()
    def cancel():
        if not animating:root.destroy()
    root.protocol("WM_DELETE_WINDOW",cancel)
    def color_mix(a,b,t):
        x=bytes.fromhex(a[1:]);y=bytes.fromhex(b[1:])
        return "#"+"".join(f"{round(v+(w-v)*t):02x}" for v,w in zip(x,y))
    def finish():
        nonlocal animating,finished
        if not acknowledged or animating:return
        try:save_setup(config,lang,chosen,variant,themes,revision,**options)
        except (OSError,ValueError) as exc:
            messagebox.showerror("FuryTS61 UNO",str(exc),parent=root);return
        if fury_assistent is not None:
            fury_assistent.offer(root,lang,report,checking=checking,demo=demo)
        animating=True;finished=True
        palette,accent,accent2,_,_=themes[chosen]
        bg,_,card,_,line,fg,muted,*_=palette
        clear();root.configure(bg=bg)
        scene=tk.Canvas(root,bg=bg,highlightthickness=0);scene.pack(fill="both",expand=True)
        started=time.monotonic()
        def animate():
            progress=min(1,(time.monotonic()-started)/.85)
            ease=1-(1-progress)**3
            w=max(scene.winfo_width(),width);h=max(scene.winfo_height(),height)
            scene.delete("all")
            cy=h*.45+(1-ease)*25
            scene.create_text(w/2,cy-40,text="FURYTS61  /  UNO",font=(family,15,"bold"),fill=color_mix(bg,accent2,ease))
            scene.create_text(w/2,cy,text=tr("Bienvenido a FuryTS61 UNO"),font=(family,25,"bold"),fill=color_mix(bg,fg,ease),width=w-50)
            scene.create_text(w/2,cy+55,text=tr("Configuración guardada"),font=(family,11),fill=color_mix(bg,muted,ease))
            scene.create_rectangle(w/2-110,cy+90,w/2+110,cy+94,fill=line,outline="")
            scene.create_rectangle(w/2-110,cy+90,w/2-110+220*ease,cy+94,fill=accent,outline="")
            if progress<1:root.after(16,animate)
            else:root.after(250,root.destroy)
        root.after(1,animate)
    def render():
        nonlocal img_ref,status_label
        i18n.set_language(lang)
        palette,accent,accent2,_,_=themes[chosen]
        bg,panel,card,card2,line,fg,muted,hover,canvas,board=palette
        fg_accent="#10131a" if sum(bytes.fromhex(accent[1:]))>470 else "#ffffff"
        clear();root.configure(bg=bg)
        base=tk.Frame(root,bg=bg,padx=20,pady=16);base.pack(fill="both",expand=True)
        header=tk.Frame(base,bg=bg);header.pack(fill="x",pady=(0,10))
        text(header,"FURYTS61  /  UNO",bg,accent2,16,True).pack(side="left")
        text(header,"Configuración inicial",bg,muted,10).pack(side="right")
        body=tk.Frame(base,bg=bg);body.pack(fill="both",expand=True)
        body.columnconfigure(0,weight=4,uniform="setup");body.columnconfigure(1,weight=5,uniform="setup");body.rowconfigure(0,weight=1)
        left=tk.Frame(body,bg=card,padx=17,pady=14,highlightbackground=line,highlightthickness=1)
        left.grid(row=0,column=0,sticky="nsew",padx=(0,6))
        right=tk.Frame(body,bg=card,padx=17,pady=14,highlightbackground=line,highlightthickness=1)
        right.grid(row=0,column=1,sticky="nsew",padx=(6,0))
        text(left,RISK_TITLE,card,accent2,15,True).pack(anchor="w",pady=(0,8))
        wrap=max(220,int(width*.43)-75)
        riskbox=tk.Frame(left,bg=card);riskbox.pack(fill="both",expand=True,pady=(0,8))
        scroll=ttk.Scrollbar(riskbox,orient="vertical");scroll.pack(side="right",fill="y")
        notice=tk.Text(riskbox,height=11,width=1,wrap="word",font=(family,10),bg=card2,fg=fg,
                       relief="flat",padx=8,pady=8,yscrollcommand=scroll.set)
        notice.pack(side="left",fill="both",expand=True);scroll.configure(command=notice.yview)
        notice.insert("1.0",risk_text());notice.configure(state="disabled")
        status_label=tk.Label(left,text="",bg=card2,fg=accent2,font=(family,10),wraplength=wrap-12,justify="left",padx=8,pady=8)
        status_label.pack(fill="x",anchor="w")
        agree=tk.BooleanVar(master=root,value=acknowledged)
        def acknowledge():
            nonlocal acknowledged
            acknowledged=agree.get()
            next_btn.config(state="normal" if acknowledged else "disabled")
        tk.Checkbutton(left,text=tr("He leído y entiendo el aviso"),variable=agree,command=acknowledge,bg=card,fg=fg,selectcolor=card2,
                       activebackground=card,activeforeground=fg,font=(family,10),wraplength=wrap,justify="left").pack(anchor="w",pady=(9,0))
        button(left,"Comprobar firmware",retry,card2,fg).pack(fill="x",pady=(6,0))
        button(left,"Permisos de hardware",lambda:permissions_dialog(root,config,options),card2,fg).pack(fill="x",pady=(5,0))
        text(right,"Personaliza tu experiencia",card,fg,15,True).pack(anchor="w")
        style=ttk.Style(root);style.theme_use("clam")
        style.configure("Welcome.TCombobox",fieldbackground=card2,background=card2,foreground=fg,arrowcolor=fg,padding=4)
        style.map("Welcome.TCombobox",fieldbackground=[("readonly",card2)],foreground=[("readonly",fg)],selectbackground=[("readonly",card2)],selectforeground=[("readonly",fg)])
        def combo(title,labels,index,callback):
            row=tk.Frame(right,bg=card);row.pack(fill="x",pady=(7,0))
            text(row,title,card,muted,9,True).pack(anchor="w")
            cb=ttk.Combobox(row,style="Welcome.TCombobox",values=labels,state="readonly");cb.pack(fill="x",pady=(2,0));cb.current(index)
            cb.bind("<<ComboboxSelected>>",lambda e:callback(cb.current()))
        lang_ids=list(i18n.LANGUAGES);theme_ids=list(themes)
        def lang_changed(i):
            nonlocal lang
            if i>=0:lang=lang_ids[i];render()
        def theme_changed(i):
            nonlocal chosen
            if i>=0:chosen=theme_ids[i];render()
        def variant_changed(i):
            nonlocal variant
            if i>=0:variant=VARIANTS[i];render()
        combo("Idioma",list(i18n.LANGUAGES.values()),lang_ids.index(lang),lang_changed)
        combo("Tema",[tr(t) for t in theme_ids],theme_ids.index(chosen),theme_changed)
        combo("Color del teclado",[tr(v) for v in VARIANTS],VARIANTS.index(variant),variant_changed)
        preview=tk.Label(right,bg=card2,fg=muted,font=(family,10),text=tr("Vista del teclado"))
        preview.pack(fill="both",expand=True,pady=(9,0))
        img_ref=None
        try:
            from PIL import Image,ImageTk
            im=product_image(assets,variant);im.thumbnail((max(250,int(width*.50)-65),100),Image.Resampling.LANCZOS)
            img_ref=ImageTk.PhotoImage(im,master=root)
            preview.config(image=img_ref,text="")
        except (ImportError,OSError,ValueError,tk.TclError):pass
        foot=tk.Frame(base,bg=bg);foot.pack(fill="x",pady=(10,0))
        next_btn=button(foot,"Continuar",finish,accent,fg_accent,state="normal" if acknowledged else "disabled")
        next_btn.pack(side="right")
        button(foot,"Salir",cancel,card2,fg).pack(side="right",padx=(0,7))
        text(foot,"Tus perfiles RGB se conservan.",bg,muted,9).pack(side="left")
    def poll():
        if animating:return
        try:
            if status_label is not None:
                value=presence.value
                key=("Modo demostración" if demo else "Teclado detectado por USB." if value is True else "Tu teclado no está conectado. Conéctalo para obtener todas las funciones de esta app no oficial." if value is False else "Comprobando conexión del teclado…")
                status_label.config(text=i18n.tr(key)+"\n"+i18n.tr("Comprobando firmware…" if checking else report.message))
            root.after(200,poll)
        except tk.TclError:pass
    render();root.after(50,poll)
    try:root.mainloop()
    finally:presence.stop()
    return finished
