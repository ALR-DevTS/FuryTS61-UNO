"""Reactive lighting, using only short-lived physical key indices.
No keyboard hooks, input injection, text reconstruction or logging.
"""
import colorsys
import math
import os
import select
import struct
import sys
import threading
import time
from collections import deque
from pathlib import Path

GAME_STYLES = ("Destello", "Onda expansiva", "Onda lateral", "Fila reactiva",
               "Columna reactiva", "Cruz reactiva", "Estela", "Doble pulso",
               "Arcoíris reactivo", "WASD gamer", "FNF gamer", "Rebote",
               "Explosión de tecla", "Ondas cuadradas", "Lluvia de tecla",
               "Rayos diagonales", "Barrido vertical", "Pulso global", "Vecinos",
               "Eco doble", "Estela cromática", "Cometa horizontal", "Anillos dobles",
               "Constelación", "FNF ondas", "FNF columnas", "FNF combo", "FNF musical")
FNF_STYLES=("FNF gamer","FNF ondas","FNF columnas","FNF combo","FNF musical")
FNF_KEYS=(31,32,35,36)  # D F J K, physical ANSI positions
FNF_COLORS=("#c24bff","#31d0ff","#21ff71","#ff4664")
FNF_IDLE=28
# Physical ANSI positions, not characters. Linux evdev codes (also Set 1 scan
# codes on Windows for non-extended keys). FN often never leaves the firmware.
_CODES = (1, *range(2, 14), 14,
          15, *range(16, 28), 43,
          58, *range(30, 41), 28,
          42, *range(44, 54), 54,
          29, 125, 56, 57, 100, 464, 127, 97)
assert len(_CODES) == 61
CODE_TO_INDEX = {code:i for i,code in enumerate(_CODES)}
# E0-prefixed PC scan codes: right Ctrl, right Alt, left Win, menu.
_EXTENDED = {0x1d:97, 0x38:100, 0x5b:125, 0x5d:127}
def windows_key_index(scan, flags):
    if flags & 0x04: return None  # E1, not a TS61 physical ANSI key
    code = _EXTENDED.get(scan) if flags & 0x02 else scan
    return CODE_TO_INDEX.get(code)

def _rgb(s):
    return tuple(bytes.fromhex(s[1:]))
def _hex(rgb):
    return "#%02x%02x%02x" % tuple(round(max(0,min(255,x))) for x in rgb)

class Reactive:
    def __init__(self, geometry, labels):
        self.geometry = geometry
        self.labels = labels
        self.events = deque(maxlen=96)
        self.generation = 0
    def press(self, index, now=None):
        if 0 <= index < 61:
            now = time.monotonic() if now is None else now
            # Deduplicate simultaneous boot and NKRO input reports.
            if self.events and any(i==index and 0<=now-t<.018 for i,t,_ in reversed(self.events)):
                return
            self.generation += 1
            self.events.append((index, now, self.generation))
    def render(self, now, style, primary, secondary, duration, base, ambient=0,
               fnf_keys=FNF_KEYS, fnf_colors=FNF_COLORS, fnf_idle=FNF_IDLE,
               auto_palette=None, levels=(0,0,0)):
        """Render short-lived press effects, using physically assigned LED indices.
        Music colors are optional; FNF ignores presses outside its four lanes.
        """
        c1,c2 = _rgb(primary),_rgb(secondary)
        auto=tuple(_rgb(c) for c in auto_palette) if auto_palette else None
        is_fnf=style in FNF_STYLES
        lane={idx:n for n,idx in enumerate(fnf_keys)} if is_fnf else {}
        lanes=tuple(_rgb(c) for c in (auto_palette or fnf_colors)) if is_fnf else ()
        volume=max(levels)
        active = [(i,(now-t)/duration,seq) for i,t,seq in self.events
                  if 0 <= now-t < duration and (not is_fnf or i in lane)]
        while self.events and now-self.events[0][1] >= duration:
            self.events.popleft()
        chord=len({j for j,t,_ in active if t<.45})
        out=[]
        for i,(r,c,x,y,*_) in enumerate(self.geometry):
            rgb = [v*ambient/100 for v in _rgb(base[i])]
            if style == "WASD gamer" and self.labels[i] in ("W","A","S","D"):
                rgb = [max(a,b*.25) for a,b in zip(rgb,c2)]
            elif is_fnf and i in lane:
                idle=fnf_idle/100
                if style=="FNF musical":
                    # Output audio only: soft idle pulses, not a detector of game accuracy.
                    idle=max(idle,.52*levels[lane[i]%3])
                rgb = [max(a,b*idle) for a,b in zip(rgb,lanes[lane[i]])]
            for j,t,seq in active:
                rr,cc,xx,yy,*_=self.geometry[j]
                dx,dy=abs(x-xx),abs(y-yy)
                d=math.hypot(dx*1.7,dy)
                fade=(1-t)**1.6
                col=(auto[(seq-1)%4] if auto else c1 if seq%2 else c2)
                if is_fnf:
                    col=lanes[lane[j]]
                    if style in ("FNF gamer","FNF musical"):v=fade if i==j else 0
                    elif style=="FNF ondas":v=max(fade if i==j else 0,max(0,1-abs(d-t*1.5)*8)*fade)
                    elif style=="FNF columnas":v=fade*max(0,1-dx*19)
                    else: # FNF combo: short chord-reactive halo around assigned lanes
                        v=fade if i==j else min(.45,chord*.13)*fade*max(0,1-d*3.2)
                elif style in ("Destello","WASD gamer"):
                    v=fade if i==j else 0
                elif style=="Onda expansiva":
                    v=max(0,1-abs(d-t*1.8)*7)*fade
                elif style=="Onda lateral":
                    v=max(0,1-abs(dx-t)*12)*fade
                elif style=="Fila reactiva":
                    v=fade*(.3+.7*max(0,1-dx*1.4)) if r==rr else 0
                elif style=="Columna reactiva":
                    v=fade*max(0,1-dx*18)
                elif style=="Cruz reactiva":
                    v=fade*max(1 if r==rr else 0,max(0,1-dx*18))
                elif style=="Estela":
                    v=fade*max(0,1-d*3) if i!=j else fade
                elif style=="Doble pulso":
                    v=fade*max(0,1-abs(d-t*1.6)*8,1-abs(d-max(0,t-.23)*1.6)*8)
                elif style=="Arcoíris reactivo":
                    v=max(0,1-abs(d-t*1.5)*6)*fade
                    if not auto:col=tuple(255*v for v in colorsys.hsv_to_rgb((seq*.13+d*.6)%1,1,1))
                elif style=="Rebote":
                    v=max(0,1-abs(dx-(1-abs(2*t-1)))*12)*fade
                elif style=="Explosión de tecla":
                    v=fade*max(0,1-d/(.11+.95*t))
                elif style=="Ondas cuadradas":
                    v=fade*max(0,1-abs(max(dx*1.7,dy)-t*1.5)*7)
                elif style=="Lluvia de tecla":
                    v=fade*max(0,1-dx*16)*max(0,1-abs(y-yy-t*1.4)*6)
                elif style=="Rayos diagonales":
                    v=fade*max(0,1-abs(dx*1.7-dy)*8)*(1-min(1,d*.48))
                elif style=="Barrido vertical":
                    v=fade*max(0,1-abs(dy-t*1.2)*7)
                elif style=="Pulso global":
                    v=fade*(.48+.52*math.cos(t*math.pi/2)**2)
                elif style=="Vecinos":
                    v=fade if i==j else .53*fade if d<=.30 else 0
                elif style=="Eco doble":
                    v=fade*max(0,1-abs(d-t*1.5)*7,.68*max(0,1-abs(d-max(0,t-.28)*1.5)*8))
                elif style=="Estela cromática":
                    v=fade*max(0,1-d*2.7)
                    col=(auto[(seq+int(d*5))%4] if auto else tuple(a+(b-a)*min(1,d*2) for a,b in zip(c1,c2)))
                elif style=="Cometa horizontal":
                    v=fade*max(0,1-abs(x-xx-t*.85)*6)*max(0,1-dy*3)
                elif style=="Anillos dobles":
                    v=fade*max(0,1-abs(d-t*1.4)*8,.72*max(0,1-abs(d-t*.7)*8))
                elif style=="Constelación":
                    v=fade*max(0,1-d/(.3+t*.8)) if i==j or (i*17+seq*7+j)%5==0 else 0
                else:v=0
                if v:
                    rgb=[max(a,b*v) for a,b in zip(rgb,col)]
            out.append(_hex(rgb))
        return out

class EventBuffer:
    def __init__(self):
        self.events=deque(maxlen=96)
        self.lock=threading.Lock()
        self.error=None
    def push(self,index):
        if index is not None:
            with self.lock:self.events.append((index,time.monotonic()))
    def drain(self):
        with self.lock:
            result=tuple(self.events);self.events.clear()
            return result
    def stop(self):
        with self.lock:self.events.clear()

def linux_keyboard_paths(sys_root=Path("/sys/class/input"),dev_root=Path("/dev/input")):
    result=[]
    for p in sys_root.glob("event*"):
        try:
            dev=p/"device"
            if (dev/"id/vendor").read_text().strip().lower()!="0603" or (dev/"id/product").read_text().strip().lower()!="0061":
                continue
            # A and Space must be present: skip consumer-only / mouse interfaces.
            words=(dev/"capabilities/key").read_text().split()
            width=struct.calcsize("L")*2
            bits=int("".join(w.zfill(width) for w in words),16)
            if bits & (1<<30) and bits & (1<<57):
                result.append(dev_root/p.name)
        except (OSError,ValueError):continue
    return sorted(result)

class LinuxKeyInput(EventBuffer):
    def __init__(self):
        super().__init__()
        self.fds=[]
        self.record=struct.Struct("@llHHi")
    def start(self):
        paths=linux_keyboard_paths()
        if not paths:raise RuntimeError("No se encontró la entrada del TS61.")
        try:
            for path in paths:self.fds.append(os.open(path,os.O_RDONLY|os.O_NONBLOCK))
        except OSError:
            self.stop()
            raise RuntimeError("Permiso de entrada TS61: actualiza la regla udev y reconecta.")
    def drain(self):
        try:
            for fd in select.select(self.fds,[],[],0)[0]:
                try:data=os.read(fd,self.record.size*64)
                except BlockingIOError:continue
                if not data:raise OSError("device disconnected")
                for _,_,typ,code,value in self.record.iter_unpack(data):
                    if typ==1 and value==1:self.push(CODE_TO_INDEX.get(code))
        except (OSError,ValueError,struct.error):
            self.error="Se desconectó la entrada del TS61."
            self.stop()
        return super().drain()
    def stop(self):
        for fd in self.fds:os.close(fd)
        self.fds=[]
        super().stop()

def new_input():
    if sys.platform=="win32":
        from windows_reactive import WindowsKeyInput
        return WindowsKeyInput()
    return LinuxKeyInput()
