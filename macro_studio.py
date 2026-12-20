"""Explicitly started, cancellable local keyboard sequences.
No key recording, no global hooks, no attempt to bypass application restrictions.
"""
import ctypes as ct
import string
import sys
import threading

ALIASES={"CONTROL":"CTRL","ESCAPE":"ESC","RETURN":"ENTER","SPACEBAR":"SPACE",
         "ESPACIO":"SPACE","ESPAÇO":"SPACE","INTRO":"ENTER"}
MODS=("CTRL","SHIFT","ALT")
KEYS=tuple(string.ascii_uppercase+string.digits)+MODS+("SPACE","ENTER","ESC","TAB","BACKSPACE","UP","DOWN","LEFT","RIGHT")
VK={k:ord(k) for k in string.ascii_uppercase+string.digits}
VK.update(CTRL=0x11, SHIFT=0x10, ALT=0x12, SPACE=0x20, ENTER=0x0D, ESC=0x1B,
          TAB=0x09,BACKSPACE=0x08,UP=0x26,DOWN=0x28,LEFT=0x25,RIGHT=0x27)
LINUX_NAMES={"CTRL":"LEFTCTRL","SHIFT":"LEFTSHIFT","ALT":"LEFTALT","ENTER":"ENTER"}
DEFAULT={"macro_sequence":"W, A, S, D","macro_hold":500,"macro_gap":150,"macro_repeat":True}

def parse_sequence(text):
    if not isinstance(text,str) or len(text)>256:raise ValueError("Secuencia de macros inválida.")
    parts=text.split(",")
    if not 1<=len(parts)<=32:raise ValueError("Secuencia de macros inválida.")
    result=[]
    for part in parts:
        chord=tuple(ALIASES.get(k.strip().upper(),k.strip().upper()) for k in part.split("+"))
        if not chord or len(chord)>4 or any(k not in KEYS for k in chord) or len(set(chord))!=len(chord):
            raise ValueError("Secuencia de macros inválida.")
        if len(chord)>1 and (any(k not in MODS for k in chord[:-1]) or chord[-1] in MODS):
            raise ValueError("Secuencia de macros inválida.")
        result.append(chord)
    return tuple(result)

def macro_settings(profile):
    out={k:profile.get(k,v) for k,v in DEFAULT.items()}
    seq=parse_sequence(out["macro_sequence"])
    if (type(out["macro_hold"]) is not int or not 50<=out["macro_hold"]<=5000 or
        type(out["macro_gap"]) is not int or not 50<=out["macro_gap"]<=5000 or
        type(out["macro_repeat"]) is not bool):
        raise ValueError("Secuencia de macros inválida.")
    out["macro_sequence"]=", ".join("+".join(chord) for chord in seq)
    return out

class LinuxKeyboard:
    def __init__(self,keys):
        try:from evdev import UInput, ecodes
        except ImportError as e:raise RuntimeError("Falta python-evdev.") from e
        self.ecodes=ecodes
        self.codes={k:getattr(ecodes,"KEY_"+LINUX_NAMES.get(k,k)) for k in KEYS}
        try:self.ui=UInput({ecodes.EV_KEY:list(set(self.codes.values()))},name="FuryTS61 UNO virtual keyboard")
        except PermissionError as e:raise RuntimeError("Sin permiso para /dev/uinput. Consulta el README.") from e
    def press(self,k):self.ui.write(self.ecodes.EV_KEY,self.codes[k],1);self.ui.syn()
    def release(self,k):self.ui.write(self.ecodes.EV_KEY,self.codes[k],0);self.ui.syn()
    def close(self):self.ui.close()

# Explicit ABI widths also permit offline structure tests on Linux.
class KEYBDINPUT(ct.Structure):
    _fields_=[("wVk",ct.c_uint16),("wScan",ct.c_uint16),("dwFlags",ct.c_uint32),
              ("time",ct.c_uint32),("dwExtraInfo",ct.c_size_t)]
class MOUSEINPUT(ct.Structure):
    _fields_=[("dx",ct.c_int32),("dy",ct.c_int32),("mouseData",ct.c_uint32),
              ("dwFlags",ct.c_uint32),("time",ct.c_uint32),("dwExtraInfo",ct.c_size_t)]
class HARDWAREINPUT(ct.Structure):
    _fields_=[("uMsg",ct.c_uint32),("wParamL",ct.c_uint16),("wParamH",ct.c_uint16)]
class INPUT_UNION(ct.Union):
    _fields_=[("ki",KEYBDINPUT),("mi",MOUSEINPUT),("hi",HARDWAREINPUT)]
class INPUT(ct.Structure):
    _anonymous_=("payload",)
    _fields_=[("type",ct.c_uint32),("payload",INPUT_UNION)]

def keyboard_input(key,up=False):
    flags=(2 if up else 0)|(1 if key in ("UP","DOWN","LEFT","RIGHT") else 0)
    return INPUT(type=1,ki=KEYBDINPUT(VK[key],0,flags,0,0))

class WindowsKeyboard:
    def __init__(self,keys):
        self.user32=ct.WinDLL("user32",use_last_error=True)
        self.send=self.user32.SendInput
        self.send.argtypes=[ct.c_uint,ct.POINTER(INPUT),ct.c_int];self.send.restype=ct.c_uint
        self.state=self.user32.GetAsyncKeyState;self.state.argtypes=[ct.c_int];self.state.restype=ct.c_short
    def _event(self,k,up):
        ev=keyboard_input(k,up)
        if self.send(1,ct.byref(ev),ct.sizeof(INPUT))!=1:
            raise RuntimeError("Windows rechazó la entrada simulada.")
    def press(self,k):
        if self.state(VK[k])&0x8000:raise RuntimeError("Suelta las teclas físicas antes de iniciar la macro.")
        self._event(k,False)
    def release(self,k):self._event(k,True)
    def close(self):pass

class DemoKeyboard:
    def __init__(self,keys):pass
    def press(self,k):pass
    def release(self,k):pass
    def close(self):pass

def backend(keys):
    if sys.platform=="win32":return WindowsKeyboard(keys)
    if sys.platform.startswith("linux"):return LinuxKeyboard(keys)
    raise RuntimeError("Sistema de macros no disponible.")

class MacroRunner:
    def __init__(self,factory=backend):
        self.factory=factory
        self.thread=None
        self.cancel=threading.Event()
        self.status=("idle", "")
    @property
    def running(self):return self.thread is not None and self.thread.is_alive()
    def start(self,settings,countdown=3,start_guard=None):
        if self.running:raise RuntimeError("Ya hay una macro activa.")
        settings=macro_settings(settings)
        self.cancel.clear();self.status=("starting","")
        self.thread=threading.Thread(target=self._run,args=(settings,countdown,start_guard),daemon=True)
        self.thread.start()
    def stop(self):
        self.cancel.set()
        if self.thread and self.thread is not threading.current_thread():self.thread.join(1.5)
        return not self.running
    def _run(self,settings,countdown,start_guard):
        keyboard=None;held=[];error=None
        sequence=parse_sequence(settings["macro_sequence"])
        try:
            keyboard=self.factory({k for chord in sequence for k in chord})
            for n in range(countdown,0,-1):
                self.status=("countdown",str(n))
                if self.cancel.wait(1):return
            if start_guard is not None and not start_guard.is_set():
                raise RuntimeError("Cambia a la aplicación de destino antes de iniciar.")
            while not self.cancel.is_set():
                for chord in sequence:
                    if self.cancel.is_set():break
                    self.status=("running","+".join(chord))
                    for key in chord:
                        if self.cancel.is_set():break
                        keyboard.press(key);held.append(key)
                    self.cancel.wait(settings["macro_hold"]/1000)
                    while held:
                        keyboard.release(held[-1]);held.pop()
                    if self.cancel.wait(settings["macro_gap"]/1000):break
                if not settings["macro_repeat"]:break
        except Exception as exc:error=str(exc)
        finally:
            if keyboard is not None:
                for k in reversed(held):
                    try:keyboard.release(k)
                    except Exception as exc:error=error or str(exc)
                try:keyboard.close()
                except Exception as exc:error=error or str(exc)
            self.status=("error",error) if error else ("idle","")
