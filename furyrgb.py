#!/usr/bin/env python3
"""FuryTS61 UNO 4.7 for the FuryCube RFG61 with the Stage 2 hotfix.
No firmware operations: runtime HID lighting only."""
import random
import argparse, array, colorsys, concurrent.futures, json, math, os, select
import shutil, subprocess, sys, threading, time
import signal, stat, tempfile, uuid
WINDOWS=sys.platform=="win32"
if WINDOWS:
    import msvcrt
else:
    import fcntl
from pathlib import Path
import i18n
from color_wheel import choose_color, stroke_points
from ui_assets import ASSETS, register_fonts, ui_family
from i18n import tr, tr_error, LANGUAGES, saved_language

VERSION="4.7"
import hardware_setup as hw
import diagnostics as diag
import review_features as review
import startup_setup
import key_sounds
import queue
from macro_studio import MacroRunner, DemoKeyboard, macro_settings, DEFAULT as MACRO_DEFAULT
from smoothing import RGBSmoother
from reactive import GAME_STYLES, FNF_STYLES, FNF_KEYS, FNF_COLORS, FNF_IDLE, Reactive, new_input
from song_colors import SOURCES, SongPalette, energy_palette_levels
from now_playing import NowPlaying
FPS_OPTIONS=(10,15,20,30,45,60,90,120)
AUDIO_DEFAULTS=("#2678ff","#45ff26","#ff4926","#8053ff")
MAGIC=bytes.fromhex("86 54 53 02")
DESCRIPTOR=bytes.fromhex("06 00 ff 09 01 a1 01 15 00 26 ff 00 75 08 95 40 09 01 81 02 95 40 09 01 91 02 95 40 09 01 b1 02 c0")
SLOTS=116
# Original firmware table at file offset 0x5554. Preserve the nine holes.
LED_MATRIX=tuple(tuple(bytes.fromhex(row)) for row in (
    "2f 30 31 32 33 34 35 36 37 38 39 3a 3b 3c",
    "2e 2d 2c 2b 2a 29 28 27 26 25 24 23 22 21",
    "14 15 16 17 18 19 1a 1b 1c 1d 1e 1f ff 20",
    "10 ff 0f 0e 0d 0c 0b 0a 09 08 07 06 05 ff",
    "13 12 11 ff ff ff 00 ff ff 01 02 03 04 ff",
))
DEFAULT_MAP=[slot for row in LED_MATRIX for slot in row if slot!=0xff]
ROWS=[
 [(k,1) for k in ["Esc","1","2","3","4","5","6","7","8","9","0","-","="]]+[("Backspace",2)],
 [("Tab",1.5)]+[(k,1) for k in "Q W E R T Y U I O P [ ]".split()]+[("\\",1.5)],
 [("Caps",1.75)]+[(k,1) for k in "A S D F G H J K L ; '".split()]+[("Enter",2.25)],
 [("Shift",2.25)]+[(k,1) for k in "Z X C V B N M , . /".split()]+[("Shift",2.75)],
 [("Ctrl",1.25),("Win",1.25),("Alt",1.25),("Space",6.25),("Alt",1.25),("Fn",1.25),("Menu",1.25),("Ctrl",1.25)]
]
KEYS=[(r,c,label,width) for r,row in enumerate(ROWS) for c,(label,width) in enumerate(row)]
assert len(KEYS)==len(DEFAULT_MAP)==61

def fnf_key_name(i):
    name=KEYS[i][2]
    if name in ("Ctrl","Shift","Alt"):
        matches=[j for j,k in enumerate(KEYS) if k[2]==name]
        if len(matches)>1:name+=" L" if i==matches[0] else " R"
    return name

def resolve_fnf_key(text):
    """Resolve typed physical key labels, never record keyboard input."""
    value=" ".join(text.strip().casefold().split())
    if text==" ":value="space"
    aliases={
        "escape":"esc","spacebar":"space","espacio":"space","espaço":"space",
        "return":"enter","intro":"enter","caps lock":"caps","capslock":"caps",
        "retroceso":"backspace","windows":"win","super":"win",
        "control":"ctrl l","minus":"-","equal":"=","comma":",",
        "period":".","slash":"/","semicolon":";","apostrophe":"'","backslash":"\\",
        "left bracket":"[","right bracket":"]",
    }
    for mod in ("ctrl","shift","alt"):
        aliases[mod]=mod+" l"
        for side,short in (("left","l"),("right","r"),("izquierda","l"),("derecha","r"),("esquerda","l"),("direita","r")):
            aliases[side+" "+mod]=mod+" "+short
            aliases[mod+" "+side]=mod+" "+short
        for short in ("l","r"):aliases[mod+"_"+short]=mod+" "+short
    value=aliases.get(value,value)
    for i,k in enumerate(KEYS):
        if k[2]!="Fn" and fnf_key_name(i).casefold()==value:return i
    raise ValueError(text)


CONFIG=(Path(os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData"/"Local")))/"FuryRGB"/"studio.json"
        if WINDOWS else Path(os.environ.get("XDG_CONFIG_HOME",str(Path.home()/".config")))/"furyrgb"/"studio.json")
UDEV="\n".join(hw.UDEV_BASE)

def discover():
    nodes=[]
    for p in Path("/sys/bus/hid/devices").glob("0003:0603:0061.*"):
        try:
            if (p/"report_descriptor").read_bytes()==DESCRIPTOR:
                nodes.extend((p/"hidraw").iterdir())
        except OSError:continue
    if len(nodes)!=1:raise RuntimeError("Conecta exactamente un FuryCube RFG61 en modo normal.")
    return Path("/dev")/nodes[0].name

def color(s):
    if not isinstance(s,str) or len(s)!=7 or s[0]!="#" or any(c not in "0123456789abcdefABCDEF" for c in s[1:]):raise ValueError("Color inválido")
    return tuple(bytes.fromhex(s[1:]))

def hexcolor(rgb):return "#%02x%02x%02x"%tuple(rgb)

def hsv(h,s=1,v=1):return tuple(round(x*255) for x in colorsys.hsv_to_rgb(h%1,s,v))

# ═══════════════════════════ Motor de efectos de música ═══════════════════════════
# Cada estilo recibe un contexto `k` (posición de la tecla + niveles de audio + tiempo)
# y devuelve (color, intensidad). `color` puede ser un índice 0-3 de la paleta de audio
# (graves, medios, agudos, pulso), un "#rrggbb" o una tupla RGB.
tau=math.tau
QUANT=40   # niveles de intensidad: menos diferencias entre frames = menos tráfico USB = más FPS reales
CATEGORIES=("Espectro","Ondas","Radiales","Partículas","Ambiente")

def cl(v):return 0.0 if v<0 else 1.0 if v>1 else v

# Geometría fija de cada tecla (se calcula una sola vez): fila, columna, x, y, banda, distancia al centro, ángulo
GEO=[]
for _r,_c,_k,_w in KEYS:
    _x=(sum(w for _,w in ROWS[_r][:_c])+_w/2)/15;_y=_r/4
    GEO.append((_r,_c,_x,_y,min(2,int(_x*3)),math.hypot((_x-.5)*2,_y-.5),math.atan2(_y-.5,_x-.5)/tau))
del _r,_c,_k,_w,_x,_y

class Ctx:
    __slots__=("r","c","x","y","band","d","angle","level","levels","bass","mid","high","volume","now")

STYLES={}   # nombre -> (categoría, función)
def reg(cat,name,fn):STYLES[name]=(cat,fn)
def V(k,x):return k.volume*cl(x)
def wave(a):return .5+.5*math.sin(a)
def rgb_hue(h):return hexcolor(hsv(h))

# ── Espectro ──
reg("Espectro","Espectro",lambda k:(k.band,min(1,k.level*1.5) if k.level>(4-k.r)/5 else .01))
reg("Espectro","Ecualizador",lambda k:(k.band,cl(k.level*5-(4-k.r))))
reg("Espectro","Picos",lambda k:(k.band,1 if k.r==4-round(k.level*4) else .3 if k.r>4-round(k.level*4) else .02))
reg("Espectro","Espectro arcoíris",lambda k:(rgb_hue(k.x*.8+k.now*.05),min(1,k.level*1.5) if k.level>(4-k.r)/5 else .01))
reg("Espectro","VU Meter",lambda k:(rgb_hue(.33*(1-k.x)),1 if k.x<k.volume else .03))
reg("Espectro","Barras horizontales",lambda k:(k.r%3,k.levels[k.r%3] if k.x<k.levels[k.r%3] else 0))
reg("Espectro","Barras dobles",lambda k:(1,V(k,1 if min(k.y,1-k.y)<k.level*.5 else 0)))
reg("Espectro","Cortina",lambda k:(2,V(k,1 if k.y<k.level else 0)))
reg("Espectro","Espejo",lambda k:(k.band,k.volume if abs(k.x-.5)*2<k.volume else 0))
reg("Espectro","Columnas espejo",lambda k:(0,V(k,1 if abs(k.x-.5)*2<k.level else 0)))
reg("Espectro","Filas espejo",lambda k:(1,V(k,1 if abs(k.y-.5)*2<k.level else 0)))
reg("Espectro","Dos tonos",lambda k:(0,k.bass) if k.x<.5 else (2,k.high))
reg("Espectro","Graves",lambda k:(0,k.bass))
reg("Espectro","Medios",lambda k:(1,k.mid))
reg("Espectro","Agudos",lambda k:(2,k.high))
reg("Espectro","Pulso",lambda k:(3,k.volume))

# ── Ondas ──
reg("Ondas","Onda",lambda k:(k.band,V(k,(.5+.5*math.cos(tau*(k.x*1.5-k.now*1.8)))**2)))
reg("Ondas","Onda inversa",lambda k:(k.band,V(k,(.5+.5*math.cos(tau*(k.x*1.5+k.now*1.8)))**2)))
reg("Ondas","Doble onda",lambda k:(1,V(k,(.5+.5*math.cos(k.x*15-k.now*5))*(.5+.5*math.cos(k.y*8+k.now*3)))))
reg("Ondas","Diagonal",lambda k:(2,V(k,wave((k.x+k.y)*12-k.now*5)**2)))
reg("Ondas","Diagonal inversa",lambda k:(3,V(k,wave((k.x-k.y)*12-k.now*5)**2)))
reg("Ondas","Serpiente",lambda k:(0,V(k,1-abs(k.y-(.5+.4*math.sin(k.x*8-k.now*4)))*5)))
reg("Ondas","Océano",lambda k:(2,V(k,wave(k.x*9+k.y*5-k.now*3))))
reg("Ondas","Prisma",lambda k:(3,V(k,.5+.5*math.cos(k.x*15+k.y*6-k.now*3))))
reg("Ondas","Marea",lambda k:(1,V(k,1-abs(k.y-(.5+.45*math.sin(k.x*5-k.now*2.5)*min(1,k.bass*1.6)))*4)))
reg("Ondas","Zigzag",lambda k:(2,V(k,1-abs(k.y-abs(((k.x*4-k.now*2)%2)-1))*4)))

# ── Radiales ──
def shock(k):
    ph=(k.now*1.1)%1
    return 0,k.bass*cl(1-abs(k.d-ph*1.3)*4)*(1-ph)
reg("Radiales","Radial",lambda k:(3,V(k,1-abs(k.d-k.bass)*3)))
reg("Radiales","Diamante",lambda k:(0,V(k,1-abs(abs(k.x-.5)*2+abs(k.y-.5)-k.bass)*3)))
reg("Radiales","Anillos",lambda k:(1,V(k,1-abs((k.d*3-k.now*2)%1-.5)*3)))
reg("Radiales","Explosión",lambda k:(2,V(k,1-abs(k.d-k.volume)*5)))
reg("Radiales","Túnel",lambda k:(3,V(k,1-abs((k.d*4+k.now*2)%1-.5)*4)))
reg("Radiales","Corazón",lambda k:(0,V(k,1-abs(k.d-(.2+k.bass*.5))*4)))
reg("Radiales","Latido",lambda k:(2,V(k,1-abs(k.d-k.bass*.7)*5)))
reg("Radiales","Ondas de choque",shock)
reg("Radiales","Espiral",lambda k:(0,V(k,(.5+.5*math.cos(k.angle*tau+k.d*12-k.now*4))**3)))
reg("Radiales","Vórtice",lambda k:(rgb_hue(k.angle+k.d*.5+k.now*.1),V(k,.5+.5*math.cos(k.angle*tau*2+k.d*10-k.now*5))))
reg("Radiales","Caleidoscopio",lambda k:(int(abs(k.x-.5)*6)%3,V(k,(.5+.5*math.cos(abs(k.x-.5)*14+abs(k.y-.5)*8-k.now*3))**2)))
reg("Radiales","Radar",lambda k:(1,V(k,1-((k.angle-k.now*.5)%1)*4)))
reg("Radiales","Órbita",lambda k:(2,V(k,1-math.hypot(k.x-(.5+.4*math.cos(k.now*3)),k.y-(.5+.4*math.sin(k.now*3)))*5)))
reg("Radiales","Centro",lambda k:(1,V(k,1 if k.d<k.volume else 0)))
reg("Radiales","Borde",lambda k:(0,V(k,1 if min(k.x,1-k.x,k.y,1-k.y)<k.volume*.3 else 0)))
reg("Radiales","Esquinas",lambda k:(2,V(k,1 if math.hypot(min(k.x,1-k.x),min(k.y,1-k.y))<k.volume*.6 else 0)))
reg("Radiales","Cruce",lambda k:(3,V(k,1 if min(abs(k.x-.5),abs(k.y-.5))<k.volume*.2 else 0)))

# ── Partículas ──
def matrix(k):
    head=(k.now*(.5+((k.c*37)%7)/9)+k.c*.31)%1.5
    dy=head-k.y
    return 1,((.2+.8*k.volume)*cl(1-dy*2.5) if dy>=0 else 0)
def fireflies(k):
    ph=math.sin(k.now*(1+((k.c*7+k.r*3)%5)/4)+k.c*2.1+k.r*1.3)
    return 3,max(0,ph)**6*(.3+.7*k.volume)
def fireworks(k):
    n=int(k.now/1.1);ph=(k.now/1.1)%1
    cx=.15+.7*abs(math.sin(n*12.9898));cy=.2+.6*abs(math.sin(n*78.233))
    dd=math.hypot(k.x-cx,(k.y-cy)*1.8)
    return rgb_hue(n*.173),cl(1-abs(dd-ph*.55)*7)*(1-ph)*(.4+.6*k.volume)
def lightning(k):
    f=int(k.now*14);cc=(f*7+3)%14
    on=abs(k.c-cc)<=1 or (k.r*5+k.c*3+f)%11==0
    return 3,(cl((k.high-.3)*3) if on else 0)
def snow(k):
    yy=(k.now*.35+((k.c*53)%11)/11)%1
    return 3,((.3+.7*k.volume)*cl(1-abs(k.y-yy)*5) if (k.c*29)%3 else 0)
reg("Partículas","Lluvia",lambda k:(k.band,k.level*max(0,1-abs(k.y-((k.now*1.5+k.c*.37)%1))*4)))
reg("Partículas","Cascada inversa",lambda k:(3,V(k,1-abs(k.y-(1-(k.now*1.5+k.c*.37)%1))*4)))
reg("Partículas","Matrix",matrix)
reg("Partículas","Nieve",snow)
reg("Partículas","Estrellas",lambda k:(3,V(k,((math.sin(k.c*77+k.r*31+int(k.now*5)*19)+1)/2)**8)))
reg("Partículas","Chispas",lambda k:(0,V(k,((math.sin(k.c*43+k.r*17+int(k.now*9)*13)+1)/2)**4)))
reg("Partículas","Luciérnagas",fireflies)
reg("Partículas","Píxeles",lambda k:(1,V(k,1 if ((k.c*17+k.r*31+int(k.now*7)*11)%19)/19<k.level else 0)))
reg("Partículas","Fuegos artificiales",fireworks)
reg("Partículas","Relámpago",lightning)
reg("Partículas","Cometa",lambda k:(3,k.volume*max(0,1-((k.now*1.3-k.x)%1)*4)))

# ── Ambiente ──
def fire(k):
    h=cl(k.volume*1.2+.15*math.sin(k.now*9+k.c*1.7));t=(1-k.y)/(h+.25)
    return rgb_hue(.01+.11*cl(t)),cl(1-t)*(.2+.8*k.volume)
reg("Ambiente","Fuego",fire)
reg("Ambiente","Arcoíris",lambda k:(rgb_hue(k.x+k.now*.15+k.y*.12),k.volume))
reg("Ambiente","Degradado vivo",lambda k:(rgb_hue(k.x*.6+k.now*.08+k.volume*.3),.25+.75*k.volume))
reg("Ambiente","Aurora",lambda k:((k.band+int(k.now/3))%3,V(k,wave(k.x*7+k.y*3-k.now*2))))
reg("Ambiente","Lava",lambda k:(1,V(k,wave(k.x*7+math.sin(k.y*5+k.now)*2-k.now*2)**2)))
reg("Ambiente","Nebulosa",lambda k:(3,V(k,wave(k.x*9+math.cos(k.y*8-k.now)+k.now)**2)))
reg("Ambiente","Plasma",lambda k:(0,V(k,.5+.5*math.sin(k.x*10+k.now*3)*math.cos(k.y*9-k.now*2))))
reg("Ambiente","Respiración",lambda k:(3,V(k,wave(k.now*2))))
reg("Ambiente","Ajedrez",lambda k:((k.r+k.c)%2,k.levels[(k.r+k.c)%2]))
reg("Ambiente","Mosaico",lambda k:(2,V(k,k.levels[(k.r+k.c)%3]/max(k.volume,.001))))

# Additional music styles, all based on the same local audio monitor.
reg("Espectro","Torres de frecuencia",lambda k:(min(3,int(k.x*4)),cl(k.level*6-(4-k.r))*(.65+.35*k.bass)))
reg("Espectro","Horizonte sonoro",lambda k:(k.band,V(k,1-abs(k.y-(1-k.level))*5)))
reg("Espectro","Tricolor dinámico",lambda k:(k.band,k.level*(.5+.5*wave(k.y*10+k.level*5))))
reg("Ondas","Marea cruzada",lambda k:(int(k.x*4)%4,V(k,wave(k.x*13-k.now*3)*wave(k.y*7+k.now*2))))
reg("Ondas","Surco musical",lambda k:((k.r+k.c)%4,V(k,1-abs(k.y-(.5+.4*math.sin(k.x*15-k.now*4)*k.mid))*4)))
reg("Ondas","Cometas gemelos",lambda k:(0 if k.x<.5 else 2,k.volume*cl(1-abs(abs(k.x-.5)*2-((k.now*.8)%1))*5)))
reg("Radiales","Halo grave",lambda k:(0,k.bass*cl(1-abs(k.d-(.15+k.bass*.75))*6)))
reg("Radiales","Constelación orbital",lambda k:(int((k.angle+1)*4)%4,V(k,wave(k.angle*tau*3+k.now*3-k.d*10)**4)))
reg("Partículas","Polvo cósmico",lambda k:(k.band,V(k,wave(k.c*5.31+k.r*17.1+k.now*(.8+k.high*3))**5)))
reg("Partículas","Lluvia de colores",lambda k:((k.c//2)%4,V(k,1-abs(k.y-((k.now*(.7+k.mid)+k.c*.17)%1))*5)))
reg("Ambiente","Cristal sonoro",lambda k:((k.r+k.c)%4,k.level*(.35+.65*wave(k.x*12+k.y*9+k.now*2))))
reg("Ambiente","Portada viva",lambda k:(min(3,int(k.x*4)),V(k,.45+.55*wave(k.now*2+k.y*4+k.x*3))))
# Original audio-reactive interpretations of the reference video.
# Each uses the selected four-color palette and goes dark during silence.
def soft_spectrum(k):
    height=cl(k.level*.8+k.volume*.2+math.sin(k.x*22+k.now*2)*k.mid*.09)
    return min(3,int(k.x*4)),V(k,cl((height-(1-k.y))*5+.35))
def rock_burst(k):
    radius=.1+.92*k.bass
    return 3 if k.d<radius*.45 else 0,V(k,cl((radius-k.d)*4+.2)*(.65+.35*k.mid))
def drifting_clouds(k):
    front=(k.now*(.23+k.mid*.48))%1.5-.25
    soft=cl(1-abs(k.x-front)*2.9)*(.55+.45*wave(k.y*5+k.x*11-k.now*1.5))
    flake=wave(k.c*13.7+k.r*5.6+k.now*(.8+k.high*4))**9
    return (2 if flake>.6 else 1),V(k,max(soft,k.high*flake))
def voice_field(k):
    # Midrange controls the width of a luminous band, not a microphone recorder.
    center=.5+.12*math.sin(k.now*2+k.x*4)
    return 1,V(k,cl(1-abs(k.y-center)/(.14+k.mid*.7))*(.2+.8*k.mid))
def liquid_creek(k):
    path=.5+.31*math.sin(k.x*8-k.now*(1.5+k.bass*3))
    return (int(k.x*3)+1)%4,V(k,cl(1-abs(k.y-path)*4)*(.35+.65*wave(k.x*19-k.now*6)))
def radial_bloom(k):
    petal=.25+.65*k.bass*(.62+.38*math.cos(k.angle*tau*5-k.now*2))
    return 3 if k.d<.18 else int((k.angle+1)*4)%4,V(k,cl((petal-k.d)*6+.25))
def falling_petals(k):
    y=(k.now*(.7+k.high*1.5)+k.c*.193)%1.4
    drift=wave(k.x*28+k.now*2+k.y*6)
    return (k.c//3)%4,V(k,cl(1-abs(k.y-y)*4)*(.4+.6*drift))
def moon_clouds(k):
    cx=.5+.26*math.sin(k.now*.7)
    dist=math.hypot((k.x-cx)*2,k.y-.43)
    moon=cl(1-dist/(.25+.55*k.bass))
    clouds=wave(k.x*10+k.y*3-k.now*1.5)**3*.45
    return 3 if moon>clouds else 2,V(k,max(moon,clouds))
def sound_mountains(k):
    height=cl(.2+k.level*.8+.28*math.sin(k.x*13+k.now*.9)*k.mid+.12*math.sin(k.x*27-k.now*2))
    return 0 if k.y>.66 else (1 if k.y>.33 else 2),V(k,cl((height-(1-k.y))*5+.22))
def silk_rain(k):
    # Sparse bright drops sweep across the middle rows with long soft tails.
    front=(k.now*(.45+k.high*1.3)+k.c*.273)%1.7
    tail=front-k.y
    drop=cl(1-tail*2.2) if 0<=tail<=.46 else 0
    return 2 if k.r in (1,2,3) else 1,V(k,drop*(.45+.55*k.level))
VIDEO_STYLES=("Espectro vertical suave","Estallido central rock","Nubes y copos","Campo de voz","Corriente líquida",
              "Floración radial","Pétalos en cascada","Luna entre nubes","Montañas sonoras","Lluvia de seda")
for _name,_cat,_fn in zip(VIDEO_STYLES,
        ("Espectro","Radiales","Ambiente","Espectro","Ondas","Radiales","Partículas","Ambiente","Espectro","Partículas"),
        (soft_spectrum,rock_burst,drifting_clouds,voice_field,liquid_creek,radial_bloom,falling_petals,moon_clouds,sound_mountains,silk_rain)):
    reg(_cat,_name,_fn)
AUDIO_STYLES=tuple(STYLES)
_ORIGINALES=("Espectro","Pulso","Graves","Medios","Agudos","Onda","Onda inversa","Radial","Espejo","Lluvia","Arcoíris","Ecualizador","Ajedrez","Aurora","Cometa","Barras horizontales",
    "Diamante","Anillos","Explosión","Túnel","Corazón","Doble onda","Diagonal","Diagonal inversa","Serpiente","Radar","Órbita","Estrellas","Chispas","Lava","Océano","Respiración",
    "Columnas espejo","Filas espejo","Cortina","Cascada inversa","Borde","Centro","Esquinas","Cruce","Espiral","Píxeles","Mosaico","Nebulosa","Plasma","Barras dobles","Latido","Prisma")
assert all(n in STYLES for n in _ORIGINALES)   # los perfiles guardados siguen siendo válidos
assert all(c in CATEGORIES for c,_ in STYLES.values())

def audio_palette(levels,style,colors,now=None,use_palette=False):
    """Devuelve los 61 colores (hex) del teclado para un estilo, niveles (graves, medios, agudos) y tiempo."""
    now=time.monotonic() if now is None else now
    entry=STYLES.get(style)
    if entry is None:return ["#000000"]*61
    fn=entry[1];rgb=[color(c) for c in colors]
    k=Ctx();k.levels=levels;k.bass,k.mid,k.high=levels;k.volume=max(levels);k.now=now
    out=[]
    for r,c,x,y,band,d,angle in GEO:
        k.r=r;k.c=c;k.x=x;k.y=y;k.band=band;k.d=d;k.angle=angle;k.level=levels[band]
        col,v=fn(k)
        base=rgb[col] if type(col) is int else color(col) if isinstance(col,str) else col
        if use_palette and type(col) is not int:
            # Map rainbow/hue-specific styles into the selected song palette too.
            hue=colorsys.rgb_to_hsv(*(ch/255 for ch in base))[0]*4
            i=int(hue)%4;f=hue-int(hue)
            base=tuple(round(a+(b-a)*f) for a,b in zip(rgb[i],rgb[(i+1)%4]))
        v=round(cl(v)*QUANT)/QUANT
        out.append(hexcolor(tuple(round(ch*v) for ch in base)))
    return out

# Paletas de colores para el modo música (graves, medios, agudos, pulso)
AUDIO_PALETTES={"Original":AUDIO_DEFAULTS,"Neón":("#ff00ea","#7a00ff","#00e5ff","#ffffff"),
    "Fuego":("#ff1a00","#ff8a00","#ffe14d","#ffffff"),"Océano":("#0033ff","#00a2ff","#00f0ff","#ffffff"),
    "Atardecer":("#ff2e63","#ff8a00","#a64dff","#ffd166"),"Bosque":("#00a844","#7dff4d","#d6ff4d","#ffffff"),
    "Hielo":("#2a6cff","#8fe3ff","#ffffff","#b9a7ff")}

# Degradados para pintar el teclado (lista de colores intermedios)
GRADIENTS={"Arcoíris":["#ff0000","#ffff00","#00ff00","#00ffff","#0000ff","#ff00ff","#ff0000"],
    "Fuego":["#ff0000","#ff7a00","#ffd000"],"Océano":["#001a66","#0077ff","#00f0ff"],
    "Atardecer":["#ff2e63","#ff8a00","#ffd166","#7b2ff7"],"Neón":["#ff00ea","#7a00ff","#00e5ff"],
    "Bosque":["#003d1a","#00b84a","#c8ff4d"],"Hielo":["#ffffff","#8fe3ff","#2a6cff"],
    "Sakura":["#ffd6e8","#ff7eb6","#b05cff"]}

def frame_for(mapping,palette,brightness):
    if len(mapping)!=61 or len(set(mapping))!=61 or not all(type(i)is int and 0<=i<SLOTS for i in mapping):
        raise ValueError("Mapa inválido")
    frame=bytearray(SLOTS*3)
    scale=max(0,min(100,brightness))/100
    for i,c in zip(mapping,palette):
        frame[i*3:i*3+3]=bytes(round(x*scale) for x in color(c))
    return bytes(frame)

def changed_blocks(frame,previous=None):
    """Group changed slots into chunks of at most 19, including nearby gaps."""
    if len(frame)!=SLOTS*3 or (previous is not None and len(previous)!=SLOTS*3):
        raise ValueError("Frame incorrecto")
    if previous is None:
        return [(i,min(19,SLOTS-i)) for i in range(0,SLOTS,19)]
    indices=[i for i in range(SLOTS) if frame[i*3:i*3+3]!=previous[i*3:i*3+3]]
    result=[]
    while indices:
        start=indices[0]
        end=next((k for k,x in enumerate(indices) if x>=start+19),len(indices))
        result.append((start,indices[end-1]-start+1))
        indices=indices[end:]
    return result

class HID:
    def __enter__(self):
        self.path=discover()
        self.fd=os.open(self.path,os.O_RDWR|os.O_NONBLOCK)
        return self
    def __exit__(self,*_):os.close(self.fd)
    def exchange(self,body,expected):
        diag.hid_tx(body)
        pkt=(b"\0"+body).ljust(65,b"\0")
        if len(pkt)!=65 or os.write(self.fd,pkt)!=65:raise RuntimeError("Envío HID incompleto")
        if not select.select([self.fd],[],[],1.5)[0]:raise RuntimeError("Sin respuesta del teclado")
        r=os.read(self.fd,64)
        if len(r)!=64 or not r.startswith(expected):raise RuntimeError("Respuesta HID inesperada: "+r[:12].hex(" "))
        diag.record("HID RX · 64 bytes · OK")
        return r
    def probe_firmware(self):
        self._firmware_report=hw.probe(self)
        if self._firmware_report.custom and self._firmware_report.active:self._custom_owned=True
        diag.record("Firmware capability: "+self._firmware_report.mode)
        return self._firmware_report
    def require_custom(self):
        report=getattr(self,"_firmware_report",None) or self.probe_firmware()
        if not report.custom:raise RuntimeError(report.message)
        return report
    def custom(self,op,extra=b""):
        if type(op) is not int or not 0<=op<=255:diag.reject()
        body=MAGIC+bytes([op])+extra
        if diag.command_kind(body) is None:diag.hid_tx(body) # raises before USB, records only alert
        if op!=0:self.require_custom()
        if op in (1,2,3):self._custom_owned=True
        r=self.exchange(body,MAGIC)
        if r[4]!=0 or r[6:8]!=bytes([19,116]):raise RuntimeError("Modo personalizado rechazado: "+r[:8].hex(" "))
        if op==4:
            if r[5]:raise RuntimeError("Custom exit not acknowledged")
            self._custom_owned=False
        return bool(r[5])
    def native(self,op,val=0):
        if not ((op==1 and val==0) or (op==2 and val in (0,1)) or (op==3 and 1<=val<=20)):
            diag.reject()
        if op!=1:
            report=getattr(self,"_firmware_report",None) or self.probe_firmware()
            if not report.native:raise RuntimeError(report.message)
        return self.exchange(bytes([0x85,op,val]),bytes([0x85,op]))
    def send_frame(self,frame,previous=None):
        if len(frame)!=SLOTS*3:raise ValueError("Frame incorrecto")
        fresh=getattr(self,"_firmware_report",None) is None
        report=self.require_custom()
        if fresh:previous=None
        if previous is None and not (report.active if fresh else self.custom(0)):
            if not self.native(1)[2]:raise RuntimeError("Enciende la iluminación desde el teclado antes de iniciar RGB.")
            if not self.custom(1):raise RuntimeError("No se activó el modo personalizado")
            previous=None
        blocks=changed_blocks(frame,previous)
        if not blocks:return
        for start,n in blocks:
            if not self.custom(2,bytes([start,n])+frame[start*3:(start+n)*3]):
                raise RuntimeError("El teclado salió del modo personalizado")
        if not self.custom(3):raise RuntimeError("No se confirmó el frame")
    def exit_custom(self):self.custom(4)
    def release_custom(self):
        if getattr(self,"_custom_owned",False):self.exit_custom()
    def restore_native(self):
        r=getattr(self,"_firmware_report",None) or self.probe_firmware()
        if not r.native:raise RuntimeError(r.message)
        if r.custom:self.exit_custom()
    def native_effect(self,n):
        self.restore_native();self.native(3,n)

class Demo:
    def __enter__(self):return self
    def __exit__(self,*_):pass
    def custom(self,op,extra=b""):return op!=4
    def native(self,op,val=0):return bytes([0x85,op,1,val])+bytes(60)
    def send_frame(self,frame,previous=None):assert len(frame)==348
    def exit_custom(self):pass
    def release_custom(self):pass
    def probe_firmware(self):return hw.Report("demo",True)
    def restore_native(self):pass
    def native_effect(self,n):self.native(3,n)

class AudioMonitor:
    """Read only the default output monitor, never the microphone."""
    def __init__(self):self.proc=None;self.stop_event=threading.Event();self.ready=threading.Event();self.levels=(0,0,0);self.color_levels=(0,0,0);self.error=None
    def start(self):
        if not shutil.which("pactl") or not shutil.which("parec"):
            raise RuntimeError("Faltan pactl/parec (instala libpulse).")
        diag.record("RUN pactl get-default-sink")
        sink=subprocess.check_output(["pactl","get-default-sink"],text=True,timeout=3).strip()
        monitor=sink+".monitor"
        diag.record("RUN pactl list short sources")
        sources=subprocess.check_output(["pactl","list","short","sources"],text=True,timeout=3)
        if not any(len(line.split())>1 and line.split()[1]==monitor for line in sources.splitlines()):
            raise RuntimeError("No se encontró el monitor de la salida de audio.")
        diag.record("RUN parec (default audio output, PCM)")
        self.proc=subprocess.Popen(["parec","--raw","--format=s16le","--rate=16000","--channels=1","--latency-msec=20","--process-time-msec=10","--device="+monitor],
                                    stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
        self.reader=threading.Thread(target=self.read,daemon=True);self.reader.start()
        return monitor
    def read(self):
        bass=mid=0.0;peak=[.025]*3;prev=[0.0]*3
        try:
            while not self.stop_event.is_set():
                data=self.proc.stdout.read(320)
                if not data:break
                if len(data)%2:data+=self.proc.stdout.read(1)
                if len(data)%2:break
                samples=array.array("h",data)
                if sys.byteorder!="little":samples.byteswap()
                sums=[0.0]*3
                for s in samples:
                    x=s/32768.0
                    bass+=.065*(x-bass);mid+=.43*(x-mid)
                    for i,v in enumerate((bass,mid-bass,x-mid)):sums[i]+=v*v
                raw=tuple(math.sqrt(v/max(1,len(samples))) for v in sums)
                for i,v in enumerate(raw):
                    peak[i]=max(v,peak[i]*.997,.025)
                    a=max(0,min(1,v/peak[i]))
                    if v<.002:a=0
                    prev[i]=.85*a+.15*prev[i] if a>prev[i] else .65*a+.35*prev[i]
                self.levels=tuple(prev);self.color_levels=energy_palette_levels(raw,prev);self.ready.set()
            if not self.stop_event.is_set():self.error="La captura de audio terminó."
        except Exception as exc:
            if not self.stop_event.is_set():self.error=str(exc)
    def stop(self):
        self.stop_event.set()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=.5)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        if self.proc:
            reader=getattr(self,"reader",None)
            if reader:reader.join(timeout=.5)
            if self.proc.stdout:self.proc.stdout.close()


# ═══════════════════════════════ Conexión al teclado ═══════════════════════════════
class HIDPersistent(HID):
    """HID que vacía respuestas viejas antes de cada envío (la conexión se mantiene abierta)."""
    def exchange(self,body,expected):
        while select.select([self.fd],[],[],0)[0]:
            try:os.read(self.fd,64)
            except BlockingIOError:break
        return super().exchange(body,expected)

if WINDOWS:
    from windows_backend import WindowsHIDTransport, WindowsAudioMonitor
    class WindowsHID(WindowsHIDTransport,HID):
        """Use the unchanged command allowlist and frame protocol."""
    HIDPersistent=WindowsHID
    AudioMonitor=WindowsAudioMonitor

class Link:
    """Mantiene el dispositivo abierto entre envíos: no se vuelve a buscar el teclado en cada frame (más FPS)."""
    def __init__(self,factory):self.factory=factory;self.dev=None
    def run(self,fn):
        try:
            if self.dev is None:
                dev=self.factory();dev.__enter__();self.dev=dev
            return fn(self.dev)
        except Exception:
            self.release();self.close();raise
    def release(self):
        if self.dev is not None:
            try:self.dev.release_custom();return True
            except Exception:diag.record("Custom exit not acknowledged");return False
        return True
    def close(self):
        dev,self.dev=self.dev,None
        if dev is not None:
            try:dev.__exit__(None,None,None)
            except Exception:pass

# ═════════════════════════════ Background playback ═════════════════════════════
# Private user-session IPC. No privileged service, automatic startup or PID-based killing.
# Linux transfers the flock descriptor; Windows uses a separate handoff gate to
# reserve the device while the child obtains its own byte-range lock.
class PlaybackLease:
    def __init__(self, directory=None):
        base=os.environ.get("XDG_RUNTIME_DIR")
        if directory:self.directory=Path(directory)
        elif WINDOWS:self.directory=CONFIG.parent/"runtime"
        else:self.directory=Path(base)/"furyrgb-ts61" if base else Path(tempfile.gettempdir())/f"furyrgb-ts61-{os.getuid()}"
        self.directory.mkdir(mode=0o700,parents=True,exist_ok=True)
        st=self.directory.lstat()
        if not stat.S_ISDIR(st.st_mode) or (not WINDOWS and (st.st_uid!=os.getuid() or st.st_mode&0o077)):
            raise RuntimeError("El directorio de reproducción no es privado.")
        self.path=self.directory/"playback.lock"
        self.gate_path=self.directory/"handoff.lock"
        self.state_path=self.directory/"playback.json"
        self.fd=None
        self.gate_fd=None

    @staticmethod
    def try_lock(path):
        flags=os.O_RDWR|os.O_CREAT|(os.O_BINARY if WINDOWS else os.O_NOFOLLOW)
        fd=os.open(path,flags,0o600)
        try:
            if WINDOWS:
                os.lseek(fd,0,os.SEEK_SET)
                msvcrt.locking(fd,msvcrt.LK_NBLCK,1)
            else:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            os.close(fd)
            import errno
            if isinstance(exc,BlockingIOError) or (WINDOWS and exc.errno in (errno.EACCES,errno.EAGAIN,errno.EDEADLK)):return None
            raise
        except BaseException:os.close(fd);raise
        return fd

    def hold_gate(self,timeout=2):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            self.gate_fd=self.try_lock(self.gate_path)
            if self.gate_fd is not None:return
            time.sleep(.02)
        raise RuntimeError("El visualizador en segundo plano no respondió.")

    def release_gate(self):
        if self.gate_fd is not None:os.close(self.gate_fd);self.gate_fd=None

    def acquire(self,handoff=False):
        if self.fd is not None:raise RuntimeError("Playback lease already held")
        if WINDOWS and not handoff:
            gate=self.try_lock(self.gate_path)
            if gate is None:return False
            try:self.fd=self.try_lock(self.path)
            finally:os.close(gate)
        else:self.fd=self.try_lock(self.path)
        return self.fd is not None

    def adopt(self,fd):
        if WINDOWS:raise RuntimeError("Windows workers acquire their own lease")
        if not os.path.samestat(os.fstat(fd),self.path.stat()):
            raise RuntimeError("Invalid inherited playback lease")
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.fd=fd

    def close(self):
        # On Linux do not explicitly unlock: a child may share the description.
        if self.fd is not None:os.close(self.fd);self.fd=None

    def read(self):
        try:
            state=json.loads(self.state_path.read_text())
            return state if isinstance(state,dict) else {}
        except (OSError,ValueError):return {}

    def write(self,state):
        temp=self.directory/("state-"+uuid.uuid4().hex+".tmp")
        try:
            fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w") as f:json.dump(state,f)
            for attempt in range(21):
                try:temp.replace(self.state_path);break
                except PermissionError:
                    if not WINDOWS or attempt==20:raise
                    time.sleep(.01)
        finally:
            temp.unlink(missing_ok=True)

    def stop_path(self,token):
        if not isinstance(token,str) or len(token)!=32 or any(c not in "0123456789abcdef" for c in token):
            raise ValueError("Invalid playback token")
        return self.directory/("stop-"+token)

    def request(self,token,reason):
        if reason not in ("resume","stop"):raise ValueError("Invalid playback request")
        path=self.stop_path(token)
        # First request wins, and a stale request cannot affect a later worker.
        try:fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        except FileExistsError:return
        with os.fdopen(fd,"w") as f:f.write(reason)

    def requested(self,token):
        try:reason=self.stop_path(token).read_text()
        except FileNotFoundError:return None
        return reason if reason in ("resume","stop") else None

    def wait_for_lease(self,timeout=15,handoff=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if self.acquire(handoff=handoff):return True
            time.sleep(.05)
        return False


def validate_music_profile(obj):
    # Copy and validate existing profile data before sending any HID commands.
    if not isinstance(obj,dict):raise ValueError("Perfil inválido")
    obj=dict(obj)
    allowed={"version","calibrated_map","map","colors","brightness","audio_fps","audio_colors","audio_source","game_style","game_colors","game_duration","game_ambient","game_source","fnf_keys","fnf_colors","fnf_idle","audio_style","sensitivity","speed","music_smooth","game_smooth","auto_cycle","cycle_secs","background_audio","background_game","theme","theme_revision","language","media_read","media_art","fnf_offset","resume_mode",*MACRO_DEFAULT}
    if set(obj)-allowed:raise ValueError("Unknown profile fields")
    if type(obj.get("version",1)) is not int or obj.get("version",1)!=1:raise ValueError("Unsupported profile version")
    if any(type(obj.get(k,True)) is not bool for k in ("media_read","media_art")):raise ValueError("Invalid privacy setting")
    offset=obj.get("fnf_offset",0)
    if type(offset) is not int or not 0<=offset<=review.MAX_OFFSET:raise ValueError("Invalid FNF offset")
    obj.update(media_read=obj.get("media_read",True),media_art=obj.get("media_art",True),fnf_offset=offset)
    m,p,b=obj["map"],obj["colors"],obj["brightness"]
    if not isinstance(m,list) or not isinstance(p,list) or len(p)!=61 or type(b)is not int or not 0<=b<=100:
        raise ValueError("Perfil inválido")
    frame_for(m,p,b)
    cm=obj.get("calibrated_map")
    if cm is not None and (not isinstance(cm,list) or cm!=m or any(type(i) is not int for i in cm)):raise ValueError("Invalid calibrated map")
    if "theme" in obj and (not isinstance(obj["theme"],str) or obj["theme"] not in THEMES):raise ValueError("Invalid theme")
    if "language" in obj and (not isinstance(obj["language"],str) or obj["language"] not in LANGUAGES):raise ValueError("Invalid language")
    if "resume_mode" in obj and obj["resume_mode"] not in ("music","gamer"):raise ValueError("Invalid mode")
    if "theme_revision" in obj and (type(obj["theme_revision"]) is not int or not 0<=obj["theme_revision"]<=1000):raise ValueError("Invalid theme revision")
    macro_settings(obj)
    fps=obj.get("audio_fps",30);ac=obj.get("audio_colors",list(AUDIO_DEFAULTS));ast=obj.get("audio_style","Espectro")
    sens=obj.get("sensitivity",100);spd=obj.get("speed",100);cyc=obj.get("cycle_secs",30);auto=obj.get("auto_cycle",False)
    keep=obj.get("background_audio",True);keep_game=obj.get("background_game",True)
    music_smooth=obj.get("music_smooth",0);game_smooth=obj.get("game_smooth",0)
    if not all(type(v)is int and 0<=v<=100 for v in (music_smooth,game_smooth)):
        raise ValueError("Ajustes de iluminación inválidos")
    obj.update(music_smooth=music_smooth,game_smooth=game_smooth)
    if type(fps)is not int or fps not in FPS_OPTIONS or not isinstance(ac,list) or len(ac)!=4 or ast not in STYLES:
        raise ValueError("Ajustes de audio inválidos")
    if not (type(sens)is int and 25<=sens<=300 and type(spd)is int and 25<=spd<=200 and type(cyc)is int and 5<=cyc<=120 and isinstance(auto,bool) and isinstance(keep,bool) and isinstance(keep_game,bool)):
        raise ValueError("Ajustes de audio inválidos")
    for c in ac:color(c)
    source=obj.get("audio_source","Manual")
    game_style=obj.get("game_style",GAME_STYLES[0]);game_colors=obj.get("game_colors",["#843cff","#00dfff"])
    game_duration=obj.get("game_duration",600);game_ambient=obj.get("game_ambient",0)
    if source not in SOURCES or game_style not in GAME_STYLES or not isinstance(game_colors,list) or len(game_colors)!=2:
        raise ValueError("Ajustes de iluminación inválidos")
    if type(game_duration)is not int or not 100<=game_duration<=2000 or type(game_ambient)is not int or not 0<=game_ambient<=100:
        raise ValueError("Ajustes de iluminación inválidos")
    for c in game_colors:color(c)
    game_source=obj.get("game_source","Manual")
    fnf_keys=obj.get("fnf_keys",list(FNF_KEYS));fnf_colors=obj.get("fnf_colors",list(FNF_COLORS))
    fnf_idle=obj.get("fnf_idle",FNF_IDLE)
    if game_source not in SOURCES or not isinstance(fnf_keys,list) or len(fnf_keys)!=4 or not all(type(i)is int and 0<=i<61 and KEYS[i][2]!="Fn" for i in fnf_keys) or len(set(fnf_keys))!=4:
        raise ValueError("Elige cuatro teclas FNF distintas.")
    if not isinstance(fnf_colors,list) or len(fnf_colors)!=4 or type(fnf_idle)is not int or not 0<=fnf_idle<=100:
        raise ValueError("Ajustes de iluminación inválidos")
    for c in fnf_colors:color(c)
    obj.update(game_source=game_source,fnf_keys=fnf_keys.copy(),fnf_colors=fnf_colors.copy(),fnf_idle=fnf_idle)
    obj.update(audio_source=source,game_style=game_style,game_colors=game_colors.copy(),game_duration=game_duration,game_ambient=game_ambient)
    obj.update(map=m.copy(),colors=p.copy(),audio_fps=fps,audio_colors=ac.copy(),audio_style=ast,
               sensitivity=sens,speed=spd,cycle_secs=cyc,auto_cycle=auto,background_audio=keep,background_game=keep_game)
    return obj


def wait_music_reconnect(lease,token,state,link,shutdown,presence=None):
    """Wait only for an already requested music session after confirmed unplug."""
    presence=presence or startup_setup.device_present
    link.close()
    state.update(role="waiting-device",fps=0);lease.write(state)
    while not shutdown.is_set() and not lease.requested(token):
        if presence() is True:
            try:report=link.run(lambda k:k.probe_firmware())
            except PermissionError:
                shutdown.wait(.5);continue
            if not report.custom:raise RuntimeError(report.message)
            state.update(role="starting");return True
        shutdown.wait(.25)
    return False


def background_loop(lease,token,profile,monitor,link,shutdown,mode="music",key_input=None):
    """Run the same frame generator and differential HID transport without Tk."""
    profile=validate_music_profile(profile)
    if mode not in ("music","gamer"):raise ValueError("Invalid playback mode")
    is_game=mode=="gamer"
    state={"role":"starting","token":token,"profile":profile,"mode":mode}
    reason=None;previous=None;count=0;last_report=time.monotonic()
    cycle=last_report+profile["cycle_secs"];period=1/profile["audio_fps"];next_presence=last_report+1
    song=SongPalette(artwork_enabled=profile["media_read"] and profile["media_art"]);smoother=RGBSmoother();offset=review.AudioOffset()
    audio_active=False;audio_attempted=False;engine=None
    try:
        if is_game:
            engine=Reactive(GEO,[k[2] for k in KEYS])
            key_input=key_input or new_input()
            key_input.start()
            song.configure(profile["game_source"])
            want_audio=profile["game_source"]!="Manual" or profile["game_style"]=="FNF musical"
        else:
            song.configure(profile["audio_source"])
            want_audio=True
        if want_audio:
            audio_attempted=True
            try:
                monitor.start();audio_active=True
                ready=getattr(monitor,"ready",None)
                if ready is not None:ready.wait(.25)
            except Exception:
                if not is_game:raise
                monitor.stop()
        while not shutdown.is_set():
            reason=lease.requested(token)
            if reason:break
            if audio_active and monitor.error:
                if not is_game:raise RuntimeError(monitor.error)
                monitor.stop();audio_active=False
            now=time.monotonic()
            if not is_game and now>=next_presence:
                next_presence=now+1
                # Only real transport sessions use hardware presence; demo/mock links do not.
                if isinstance(link,Link) and startup_setup.device_present() is False:
                    previous=None;count=0
                    wait_music_reconnect(lease,token,state,link,shutdown);continue
            if is_game:
                for index,t in key_input.drain():engine.press(index,t)
                if key_input.error:raise RuntimeError(key_input.error)
                now=time.monotonic()
                levels=monitor.levels if audio_active else (0,0,0)
                if profile["game_style"] in FNF_STYLES:levels=offset.apply(levels,now,profile["fnf_offset"])
                manual=profile["fnf_colors"] if profile["game_style"] in FNF_STYLES else profile["game_colors"]*2
                auto=song.colors(getattr(monitor,"color_levels",levels) if audio_active else levels,manual) if profile["game_source"]!="Manual" else None
                colors=engine.render(now,profile["game_style"],*profile["game_colors"],profile["game_duration"]/1000,profile["colors"],profile["game_ambient"],
                                     fnf_keys=profile["fnf_keys"],fnf_colors=profile["fnf_colors"],fnf_idle=profile["fnf_idle"],auto_palette=auto,levels=levels)
            else:
                if profile["auto_cycle"] and now>=cycle:
                    names=list(STYLES)
                    profile["audio_style"]=names[(names.index(profile["audio_style"])+1)%len(names)]
                    cycle=now+profile["cycle_secs"]
                levels=tuple(min(1,v*profile["sensitivity"]/100) for v in monitor.levels)
                palette=song.colors(getattr(monitor,"color_levels",levels),profile["audio_colors"])
                colors=audio_palette(levels,profile["audio_style"],palette,now*profile["speed"]/100,profile["audio_source"]!="Manual")
            colors=smoother.apply(colors,profile["game_smooth"] if is_game else profile["music_smooth"],now,immediate_attack=is_game)
            frame=frame_for(profile["map"],colors,profile["brightness"])
            if frame!=previous:
                try:link.run(lambda k:k.send_frame(frame,previous))
                except Exception:
                    if is_game or startup_setup.device_present() is not False:raise
                    previous=None;count=0
                    wait_music_reconnect(lease,token,state,link,shutdown)
                    continue
                previous=frame;count+=1
            if state["role"]=="starting" or now-last_report>=1:
                state.update(role="background",fps=round(count/max(.001,now-last_report),1) if now-last_report>=1 else 0)
                lease.write(state)
                last_report=now;count=0
            shutdown.wait(max(0,now+period-time.monotonic()))
        reason=reason or "stop"
        if link.release() is False:raise RuntimeError("Custom exit not acknowledged")
        state.update(role="stopped",reason=reason);lease.write(state)
        return 0
    except Exception as exc:
        state.update(role="error",error=str(exc));lease.write(state)
        return 1
    finally:
        song.stop()
        try:
            if key_input is not None:key_input.stop()
        finally:
            try:
                if audio_attempted:monitor.stop()
            finally:
                link.release()
                link.close();lease.stop_path(token).unlink(missing_ok=True)


def app_command(*arguments):
    # A PyInstaller build runs its own executable, not a Python script path.
    return [sys.executable,*arguments] if getattr(sys,"frozen",False) else [sys.executable,str(Path(__file__).resolve()),*arguments]


def run_background_worker(fd,token):
    lease=PlaybackLease()
    if WINDOWS:
        state=lease.read()
        if state.get("role")!="starting" or state.get("token")!=token:
            raise RuntimeError("Invalid background session")
        if not lease.wait_for_lease(10,handoff=True):
            raise RuntimeError("El visualizador en segundo plano no respondió.")
    else:lease.adopt(fd)
    try:
        state=lease.read()
        if state.get("role")!="starting" or state.get("token")!=token:
            raise RuntimeError("Invalid background session")
        shutdown=threading.Event()
        signal.signal(signal.SIGTERM,lambda *_:shutdown.set())
        signal.signal(signal.SIGINT,lambda *_:shutdown.set())
        if state.get("mode")=="gamer" and not startup_setup.option(CONFIG,"gamer_allowed"):
            lease.write(dict(role="error",token=token,error="Gamer permission not granted"));return 1
        link=Link(HIDPersistent)
        try:
            report=link.run(lambda k:k.probe_firmware())
            if not report.custom:raise RuntimeError(report.message)
            return background_loop(lease,token,state["profile"],AudioMonitor(),link,shutdown,mode=state.get("mode","music"))
        except Exception as exc:
            lease.write(dict(role="error",token=token,error=str(exc)));return 1
        finally:link.close()
    finally:
        lease.close()


def music_session():
    """Explicit foreground user-session music worker, suitable for systemd-run."""
    if WINDOWS:raise RuntimeError("music-session is Linux-only")
    if os.geteuid()==0:raise RuntimeError("Do not run UNO as root")
    if not startup_setup.complete(CONFIG):raise RuntimeError("Complete UNO setup before starting music-session")
    lease=PlaybackLease()
    if not lease.acquire():raise RuntimeError("Another UNO session owns the keyboard")
    token=uuid.uuid4().hex;shutdown=threading.Event();link=Link(HIDPersistent)
    try:
        profile=validate_music_profile(review.read_profile(CONFIG))
        signal.signal(signal.SIGTERM,lambda *_:shutdown.set())
        signal.signal(signal.SIGINT,lambda *_:shutdown.set())
        state=dict(role="starting",token=token,profile=profile,mode="music")
        lease.write(state)
        # A manual service start may wait for an unplugged keyboard; no startup at login.
        if startup_setup.device_present() is False:
            if not wait_music_reconnect(lease,token,state,link,shutdown):
                state.update(role="stopped",reason=lease.requested(token) or "stop");lease.write(state);return 0
        else:
            report=link.run(lambda k:k.probe_firmware())
            if not report.custom:raise RuntimeError(report.message)
        return background_loop(lease,token,profile,AudioMonitor(),link,shutdown,mode="music")
    except Exception as exc:
        lease.write(dict(role="error",token=token,error=str(exc)));raise
    finally:
        link.release();link.close();lease.stop_path(token).unlink(missing_ok=True);lease.close()


def launch_background(lease,profile,mode="music"):
    diag.record("Background playback handoff requested")
    if mode not in ("music","gamer"):raise ValueError("Invalid playback mode")
    if not WINDOWS and os.geteuid()==0:raise RuntimeError("No ejecutes FuryTS61 UNO como root.")
    token=uuid.uuid4().hex
    profile=validate_music_profile(profile)
    proc=None
    if WINDOWS:lease.hold_gate()
    try:
        lease.write({"role":"starting","token":token,"profile":profile,"mode":mode})
        kwargs=dict(stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        env=os.environ.copy()
        if getattr(sys,"frozen",False):env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
        kwargs["env"]=env
        if WINDOWS:
            kwargs["creationflags"]=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP
            proc=subprocess.Popen(app_command("music-worker","--token",token),**kwargs)
            lease.close() # Child obtains its own lock; gate prevents a third process from taking it.
        else:
            proc=subprocess.Popen(app_command("music-worker","--lease-fd",str(lease.fd),"--token",token),
                start_new_session=True,pass_fds=(lease.fd,),**kwargs)
        end=time.monotonic()+15
        while time.monotonic()<end:
            state=lease.read()
            if state.get("token")==token:
                if state.get("role") in ("background","waiting-device") and proc.poll() is None:return
                if state.get("role")=="error":raise RuntimeError(state.get("error","Background playback failed"))
            if proc.poll() is not None:raise RuntimeError("El visualizador en segundo plano terminó.")
            time.sleep(.05)
        raise RuntimeError("El visualizador en segundo plano no respondió.")
    except BaseException:
        if proc is not None and proc.poll() is None:
            lease.request(token,"stop")
            if not WINDOWS:proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                if WINDOWS:proc.kill()
                else:
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                proc.wait()
        if WINDOWS and lease.fd is None and not lease.wait_for_lease(5,handoff=True):
            raise RuntimeError("El visualizador en segundo plano no respondió.")
        lease.write({"role":"gui"})
        raise
    finally:
        if WINDOWS:lease.release_gate()


def enter_gui(lease):
    """Acquire exclusive ownership, requesting a safe handback from a worker."""
    if lease.acquire():
        lease.write({"role":"gui"})
        return None
    state=lease.read()
    if state.get("role") not in ("starting","background","waiting-device"):
        raise RuntimeError("FuryTS61 UNO ya está abierto.")
    token=state["token"]
    lease.request(token,"resume")
    if not lease.wait_for_lease():raise RuntimeError("El visualizador en segundo plano no respondió.")
    state=lease.read()
    profile=state.get("profile") if state.get("token")==token and state.get("reason")=="resume" and state.get("role")=="stopped" else None
    if profile is not None and state.get("mode")=="gamer":profile=dict(profile,resume_mode="gamer")
    lease.write({"role":"gui"})
    return profile


def background_command(command):
    command={"playback-status":"music-status","playback-stop":"music-stop"}.get(command,command)
    lease=PlaybackLease()
    try:
        if lease.acquire():
            state=lease.read()
            if command=="music-status" and state.get("role")=="error":
                print(tr("Error en segundo plano: ")+tr_error(state.get("error","")))
            else:print(tr("No hay visualizador en segundo plano."))
            return 0
        state=lease.read()
        if state.get("role") not in ("starting","background","waiting-device"):
            print(tr("FuryTS61 UNO está abierto; utiliza el botón Detener."))
            return 0
        if command=="music-status":
            if state.get("role")=="waiting-device":print(tr("Esperando que se reconecte el TS61…"));return 0
            profile=state.get("profile",{})
            gamer=state.get("mode")=="gamer"
            print(tr("Gamer en segundo plano: {effect} · {fps} FPS" if gamer else "Visualizador en segundo plano: {effect} · {fps} FPS",effect=tr(profile.get("game_style" if gamer else "audio_style","")),fps=state.get("fps",0)))
            return 0
        lease.request(state["token"],"stop")
        if not lease.wait_for_lease():raise RuntimeError("El visualizador en segundo plano no respondió.")
        state=lease.read()
        if state.get("role")=="error":raise RuntimeError(state.get("error",""))
        print(tr("Visualizador en segundo plano detenido."))
        return 0
    finally:lease.close()


# ═══════════════════════════════ Interfaz gráfica ═══════════════════════════════
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk, font as tkfont
except ImportError:
    tk=None

# Interface-only themes; hardware colors, audio effects and profiles stay unchanged.
# Palette order: background, header, card, input, border, text, muted, hover, canvas, board.
NEUTRAL=("#090b0f","#10141a","#171c24","#212835","#2a3340","#eef2f6","#8793a3","#2e3848","#0b0e13","#12171f")
PURPLE=("#100b19","#181125","#20162f","#302143","#493461","#f5eeff","#b7a5cd","#402b5d","#130d20","#1b112b")
THEMES={
    "Fury Command":(("#0b1018","#101823","#151e2b","#202d3d","#2b3b4d","#eef4fa","#a2b2c4","#2a4050","#0d1521","#101b29"),"#20c7c5","#72f6e9",False,False),
    "Fury Strike":(("#090b0e","#101216","#16191e","#20242b","#363b44","#f5f6f8","#a0a5b0","#292e36","#080a0d","#101318"),"#cf2439","#ff687c",False,False),
    "Violeta":(PURPLE,"#7541cf","#c8a9ff",False,False),
    "Fury Rojo":(("#110b0d","#1d1216","#26181c","#36242a","#50323b","#fff1f2","#c4a3aa","#482e37","#160d10","#211318"),"#c73f45","#ff9a9e",False,False),
    "Cian":(("#081217","#102026","#152b33","#203d46","#34545f","#e7faff","#a5cbd5","#2b505d","#0b191e","#10272e"),"#087d93","#80efff",False,False),
    "Verde":(("#0b150f","#12221a","#1a2c22","#253f30","#385847","#effff3","#aacbb7","#30543f","#0c1b12","#16291d"),"#237c4a","#9aefb5",False,False),
    "OLED":(("#000000","#080808","#111111","#1a1a1a","#353535","#fafafa","#adadad","#303030","#030303","#0a0a0a"),"#454545","#dedede",False,False),
    "Azul medianoche":(("#091326","#0e1d38","#142847","#1e365a","#34517d","#eff5ff","#a9c0e6","#2a4471","#0b1830","#11213e"),"#285cc7","#a2c5ff",False,False),
    "Rosa neón":(("#180c1b","#241229","#331a39","#48244d","#66376b","#fff0ff","#d8afd9","#5c3066","#1c1021","#28142f"),"#a733a5","#f4a4ec",False,False),
    "Claro":(("#edf0f6","#f8f9fc","#ffffff","#e4e9f2","#c0cad9","#19243a","#4e5d76","#d4ddec","#e0e5ef","#f1f4f9"),"#3459ce","#24449f",True,False),
    "Retro Blocks":(("#b9c4cf","#e2e5e7","#f4f5f3","#d7dcdf","#8695a1","#202a33","#465560","#bec9d1","#a8b8c6","#e4e8e9"),"#275bb3","#163b7b",True,True),
}
DEFAULT_THEME="Fury Command"
THEME_REVISION=4
BG,PANEL,CARD,CARD2,LINE,FG,MUTED,HOVER,CANVAS_BG,BOARD_BG=THEMES[DEFAULT_THEME][0]
_,ACCENT,ACCENT2,IS_LIGHT,IS_RETRO=THEMES[DEFAULT_THEME]
OK="#37d67a";BAD="#ff5a4d"

def apply_theme(name):
    global ACCENT,ACCENT2,BG,PANEL,CARD,CARD2,LINE,FG,MUTED,HOVER,CANVAS_BG,BOARD_BG,IS_LIGHT,IS_RETRO,OK,BAD
    name=name if name in THEMES else DEFAULT_THEME
    palette,ACCENT,ACCENT2,IS_LIGHT,IS_RETRO=THEMES[name]
    BG,PANEL,CARD,CARD2,LINE,FG,MUTED,HOVER,CANVAS_BG,BOARD_BG=palette
    OK,BAD=("#19743e","#b62d31") if IS_LIGHT else ("#37d67a","#ff5a4d")

def saved_theme():
    try:
        profile=json.loads(CONFIG.read_text())
        # Migrate the appearance once; existing LED maps and colors are left unchanged.
        if profile.get("theme_revision")!=THEME_REVISION:return DEFAULT_THEME
        name=profile.get("theme",DEFAULT_THEME)
    except (OSError,ValueError,AttributeError):name=DEFAULT_THEME
    return name if name in THEMES else DEFAULT_THEME

def mix(a,b,t):
    return hexcolor(tuple(round(x+(y-x)*t) for x,y in zip(color(a),color(b))))
def shade(c,f):return hexcolor(tuple(min(255,round(x*f)) for x in color(c)))
def lum(rgb):return .299*rgb[0]+.587*rgb[1]+.114*rgb[2]
def contrast_text(c):
    def linear(x):
        x=x/255
        return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    r,g,b=map(linear,color(c));l=.2126*r+.7152*g+.0722*b
    return "#ffffff" if 1.05/(l+.05)>=(l+.05)/.05 else "#09060f"

def gradient_at(stops,t):
    t=cl(t)*(len(stops)-1);i=min(int(t),len(stops)-2);return mix(stops[i],stops[i+1],t-i)
def rrect(x1,y1,x2,y2,r):
    return [x1+r,y1,x1+r,y1,x2-r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y1+r,x2,y2-r,x2,y2-r,x2,y2,x2-r,y2,x2-r,y2,
            x1+r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y2-r,x1,y1+r,x1,y1+r,x1,y1]

# ── Widgets con el estilo de la app ──
DISPLAY_FAMILY="TkDefaultFont"
def label(p,text="",size=10,fg=None,bold=False,bg=None,var=None,family=None,**kw):
    opts={"textvariable":var} if var is not None else {"text":tr(text)}
    return tk.Label(p,bg=bg or p.cget("bg"),fg=fg or FG,font=(family or DISPLAY_FAMILY,size,"bold" if bold else "normal"),**opts,**kw)

def button(p,text,cmd,kind="normal",size=10,padx=12,pady=7,**kw):
    bgc={"normal":CARD2,"accent":ACCENT,"ghost":CARD}[kind]
    hov={"normal":HOVER,"accent":ACCENT2,"ghost":CARD2}[kind]
    fgc=contrast_text(bgc) if kind=="accent" else FG
    hfg=contrast_text(hov) if kind=="accent" else FG
    b=tk.Button(p,text=tr(text),command=cmd,bg=bgc,fg=fgc,activebackground=hov,activeforeground=hfg,relief="raised" if IS_RETRO else "flat",bd=2 if IS_RETRO else 0,
                padx=padx,pady=pady,cursor="hand2",highlightthickness=0,font=(DISPLAY_FAMILY,size,"bold" if kind=="accent" else "normal"),**kw)
    b.bind("<Enter>",lambda e:b.configure(bg=hov,fg=hfg));b.bind("<Leave>",lambda e:b.configure(bg=bgc,fg=fgc))
    return b

def toggle(p,text,var,value):
    return tk.Radiobutton(p,text=tr(text),variable=var,value=value,indicatoron=0,anchor="w",bg=CARD2,fg=FG,selectcolor=mix(CARD2,ACCENT,.30),
        activebackground=HOVER,activeforeground=FG,relief="raised" if IS_RETRO else "flat",bd=2 if IS_RETRO else 0,padx=12,pady=5,cursor="hand2",highlightthickness=0)

def check(p,text,var,cmd=None,bg=None):
    bg=CARD if bg is None else bg
    return tk.Checkbutton(p,text=tr(text),variable=var,command=cmd,bg=bg,fg=FG,selectcolor=CARD2,activebackground=bg,activeforeground=FG,
        highlightthickness=0,bd=0,cursor="hand2")

def slider(p,text,var,lo,hi,cmd=None,fmt="{}"):
    bg=p.cget("bg");f=tk.Frame(p,bg=bg);top=tk.Frame(f,bg=bg);top.pack(fill="x")
    label(top,text,9,MUTED,bg=bg).pack(side="left")
    val=tk.Label(top,bg=bg,fg=FG,font=(DISPLAY_FAMILY,9,"bold"));val.pack(side="right")
    def update(*_):
        try:val.configure(text=fmt.format(var.get()))
        except tk.TclError:pass
    tk.Scale(f,from_=lo,to=hi,orient="horizontal",variable=var,showvalue=0,sliderrelief="flat",sliderlength=18,width=10,bd=0,
        highlightthickness=0,bg=ACCENT,troughcolor=CARD2,activebackground=ACCENT2,command=lambda v:cmd() if cmd else None).pack(fill="x")
    var.trace_add("write",update);update()
    return f

def card(p,title):
    outer=tk.Frame(p,bg=CARD,highlightbackground=LINE,highlightthickness=1)
    head=tk.Frame(outer,bg=CARD);head.pack(fill="x",padx=12,pady=(9,4))
    tk.Frame(head,bg=ACCENT,width=3,height=12).pack(side="left",padx=(0,7))
    label(head,tr(title).upper(),9,MUTED,True,bg=CARD,family=DISPLAY_FAMILY).pack(side="left")
    inner=tk.Frame(outer,bg=CARD);inner.pack(fill="both",expand=True,padx=12,pady=(0,10))
    return outer,inner,head

class Studio:
    PAGES=("Inicio","Iluminación","Música","Gamer","Macros y AFK","Efectos nativos","Calibración")
    EDITOR_PAGES=PAGES[1:]
    TOOLS=(("brush","Pincel","B"),("erase","Borrador","E"),("pick","Cuentagotas","I"),("fill","Relleno","G"),("select","Selección","S"),("gradient","Degradado","D"))
    CURSORS={"brush":"pencil","erase":"circle","pick":"target","fill":"spraycan","select":"arrow","gradient":"crosshair"}
    SWATCHES=("#ff0000","#ff7a00","#ffd000","#a6ff00","#00ff40","#00ffc8","#00d0ff","#0060ff","#4000ff","#a000ff","#ff00e5","#ff0070","#ffffff","#a8b3c2","#4a5566","#000000")
    MODS=("Ctrl","Win","Alt","Fn","Menu","Shift","Caps","Tab")

    # ───────────────────────────── construcción ─────────────────────────────
    def __init__(self,demo=False,theme=DEFAULT_THEME,lease=None,resume_profile=None):
        self.lease=lease;self.resume_profile=resume_profile
        self.demo=demo;self.theme_name=theme;self.language=i18n.LANG
        self.link=Link(Demo if demo else HIDPersistent)
        self.executor=concurrent.futures.ThreadPoolExecutor(max_workers=1)
        register_fonts()
        self.root=root=tk.Tk()
        global DISPLAY_FAMILY
        DISPLAY_FAMILY=ui_family(tkfont.families(root))
        if DISPLAY_FAMILY!="TkDefaultFont":
            for font_name in ("TkDefaultFont","TkTextFont","TkMenuFont","TkHeadingFont","TkCaptionFont","TkSmallCaptionFont","TkIconFont","TkTooltipFont"):
                try:tkfont.nametofont(font_name,root=root).configure(family=DISPLAY_FAMILY)
                except tk.TclError:pass
        root.title(f"FuryTS61 UNO {VERSION}"+(" · "+tr("Windows 11 x64: probado en hardware") if WINDOWS else ""));root.geometry("1280x740");root.minsize(1120,660);root.configure(bg=BG)
        root.option_add("*Font",(DISPLAY_FAMILY,10))
        for opt,val in (("background",CARD2),("foreground",FG),("selectBackground",ACCENT),("selectForeground",contrast_text(ACCENT))):
            root.option_add("*TCombobox*Listbox."+opt,val)
        self.init_state();self.init_styles();self.build_menu();self.build_header();self.build_statusbar();self.build_body();self.bind_keys()
        try:self.apply_profile(review.read_profile(CONFIG))
        except (OSError,ValueError,KeyError,TypeError):pass
        self.sync_ui();self.show_page("Inicio");self.set_brush(self.brush.get());self.set_brush2(self.brush2.get())

    def init_state(self):
        self.mapping=DEFAULT_MAP.copy();self.palette=[hexcolor(hsv(i/61,.8,.8)) for i in range(61)]
        self.selected={0};self.focus=0;self.hover=None;self.drag=None;self.drag_seen=set();self.last_drag_xy=None
        self.paint_focus=True
        self.undo_stack=[];self.redo_stack=[];self.recent=[]
        self.rects=[];self.poly=[];self.txt=[];self.idx=[];self.unit=50;self.page="Iluminación"
        self.brightness=tk.IntVar(value=60);self.brush=tk.StringVar(value=ACCENT);self.brush2=tk.StringVar(value="#2a6cff")
        self.tool=tk.StringVar(value="brush");self.live=tk.BooleanVar(value=True)
        self.hexvar=tk.StringVar();self.H=tk.IntVar();self.S=tk.IntVar();self.V=tk.IntVar();self._lock=False
        self.grad_name=tk.StringVar(value="Arcoíris");self.grad_dir=tk.StringVar(value="Horizontal")
        self.raw=tk.IntVar(value=self.mapping[0]);self.show_idx=tk.BooleanVar(value=False)
        self.sel_text=tk.StringVar();self.status=tk.StringVar(value=tr("Modo demostración" if self.demo else "Listo para conectar"))
        self.sound_session=key_sounds.Session(input_factory=new_input)
        self.sound_choice=tk.StringVar(value=key_sounds.PRESETS[0]);self.sound_volume=tk.IntVar(value=20)
        self.sound_state=tk.StringVar(value=tr("Sonidos desactivados"));self.sound_loading=False
        self.mode=tk.StringVar(value="Editor");self.mode_display=tk.StringVar(value=tr("Editor"));self.pill=tk.StringVar(value=tr("○  Sin conexión"))
        self.mode.trace_add("write",lambda *_:self.mode_display.set(tr(self.mode.get())))
        self.style_name=tk.StringVar(value="Espectro");self.style_info=tk.StringVar()
        self.last_fps="30";self.fps=tk.StringVar(value="30");self.sens=tk.IntVar(value=100);self.speed=tk.IntVar(value=100)
        self.macro_runner=MacroRunner(DemoKeyboard) if self.demo else MacroRunner()
        self.macro_config=MACRO_DEFAULT.copy();self.macro_guard=threading.Event();self.macro_last_active=None
        self.macro_sequence=tk.StringVar(value=MACRO_DEFAULT["macro_sequence"])
        self.macro_hold=tk.IntVar(value=MACRO_DEFAULT["macro_hold"])
        self.macro_gap=tk.IntVar(value=MACRO_DEFAULT["macro_gap"])
        self.macro_repeat=tk.BooleanVar(value=True)
        self.macro_status=tk.StringVar(value=tr("Macro detenida"))
        self.music_smooth=tk.IntVar(value=0);self.game_smooth=tk.IntVar(value=0);self.smoother=RGBSmoother()
        self.keep_audio=tk.BooleanVar(value=True);self.keep_game=tk.BooleanVar(value=True)
        self.audio_source=tk.StringVar(value="Manual");self.song_source_label=tk.StringVar(value="")
        self.presence=startup_setup.Presence();self.protocol_ready=False;self.connected_at=0.0;self.previous_presence=None;self.reconnect_pending=False
        self.firmware=hw.Report("demo" if self.demo else "unknown");self.firmware_text=tk.StringVar(value=tr(self.firmware.message))
        self.calibrated_map=None;self.calibrating=False;self.calibration_ack=None;self.map_status=tk.StringVar(value=tr("Mapa sin calibrar"))
        self.product_variant=tk.StringVar(value=startup_setup.appearance(CONFIG))
        self.media_cover_data=None;self.media_cover_photo=None
        self.media_read=tk.BooleanVar(value=True);self.media_art=tk.BooleanVar(value=True);self.fnf_offset=tk.IntVar(value=0);self.audio_offset=review.AudioOffset()
        self.media=NowPlaying();self.media_title=tk.StringVar(value=tr("Sin reproducción detectada"))
        self.media_detail=tk.StringVar(value=tr("Metadatos del reproductor"))
        self.media_status=tk.StringVar(value="—");self.next_media=0.0
        self.song=SongPalette();self.song_colors_preview=None
        self.game_style=tk.StringVar(value=GAME_STYLES[0])
        self.game_colors=["#843cff","#00dfff"];self.game_duration=tk.IntVar(value=600);self.game_ambient=tk.IntVar(value=0)
        self.game_buttons=[];self.game_input=None
        self.game_engine=None;self.game_source=tk.StringVar(value="Manual");self.game_source_label=tk.StringVar(value="")
        self.game_palette_preview=None;self.game_audio_attempted=False;self.game_audio_note=""
        self.fnf_keys=list(FNF_KEYS);self.fnf_colors=list(FNF_COLORS);self.fnf_idle=tk.IntVar(value=FNF_IDLE)
        self.fnf_summary=tk.StringVar(value="")
        self.auto_cycle=tk.BooleanVar(value=False);self.cycle_secs=tk.IntVar(value=30);self.audio_colors=list(AUDIO_DEFAULTS)
        self.audio_btns=[];self.recent_sw=[];self.audio=None;self.live_preview=None;self.last_sent=None
        self.future=None;self.native_pending=None;self.pending=False;self.audio_epoch=0;self.next_frame=0.0;self.next_preview=0.0
        self.audio_count=0;self.sent_fps=None;self.audio_started=time.monotonic();self.next_cycle=0.0;self.save_job=None;self.live_job=None
        self.tool.trace_add("write",lambda *a:self.update_cursor())
        self.show_idx.trace_add("write",lambda *a:self.refresh_idx())

    def init_styles(self):
        s=ttk.Style(self.root);s.theme_use("clam")
        s.configure("TCombobox",fieldbackground=CARD2,background=CARD2,foreground=FG,arrowcolor=FG,bordercolor=LINE,lightcolor=CARD2,darkcolor=CARD2,
            selectbackground=CARD2,selectforeground=FG,padding=4)
        s.map("TCombobox",fieldbackground=[("readonly",CARD2)],foreground=[("readonly",FG)],selectbackground=[("readonly",CARD2)],
            selectforeground=[("readonly",FG)],arrowcolor=[("active",ACCENT2)])
        s.configure("Fury.Treeview",background=CARD2,fieldbackground=CARD2,foreground=FG,rowheight=24,borderwidth=0,relief="flat")
        s.map("Fury.Treeview",background=[("selected",ACCENT)],foreground=[("selected",contrast_text(ACCENT))])
        s.layout("Fury.Treeview",[("Treeview.treearea",{"sticky":"nswe"})])
        s.configure("Vertical.TScrollbar",background=CARD2,troughcolor=CARD,bordercolor=CARD,arrowcolor=FG,lightcolor=CARD2,darkcolor=CARD2)

    def build_menu(self):
        r=self.root;kw=dict(tearoff=0,bg=PANEL,fg=FG,activebackground=ACCENT,activeforeground=contrast_text(ACCENT),bd=0)
        bar=tk.Menu(r,**kw);r.config(menu=bar)
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Archivo"),menu=m)
        m.add_command(label=tr("Exportar perfil…"),command=self.export);m.add_command(label=tr("Cargar perfil…"),command=self.load)
        m.add_separator();m.add_command(label=tr("Salir"),command=self.close)
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Edición"),menu=m)
        m.add_command(label=tr("Deshacer  (Ctrl+Z)"),command=self.undo);m.add_command(label=tr("Rehacer  (Ctrl+Y)"),command=self.redo)
        m.add_separator();m.add_command(label=tr("Seleccionar todo  (Ctrl+A)"),command=self.select_all)
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Teclado"),menu=m)
        m.add_command(label=tr("Conectar"),command=self.connect);m.add_command(label=tr("Aplicar al teclado  (Ctrl+Enter)"),command=self.apply)
        m.add_command(label=tr("Restaurar modo nativo"),command=self.original);m.add_separator()
        m.add_command(label=tr("Restablecer mapa de LEDs"),command=self.resetmap)
        m.add_command(label=tr("Sonidos del teclado"),command=self.sound_settings)
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Tema"),menu=m)
        m.add_command(label=tr("Elegir tema…"),command=self.theme_picker);m.add_separator()
        for name in THEMES:m.add_command(label=tr(name)+("  ✓" if name==self.theme_name else ""),command=lambda n=name:self.confirm_theme(n))
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Idioma"),menu=m)
        for code,name in LANGUAGES.items():
            m.add_command(label=name+("  ✓" if code==self.language else ""),command=lambda code=code:self.set_language(code))
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Ayuda"),menu=m)
        m.add_command(label=tr("Atajos de teclado"),command=self.show_help)
        m.add_command(label=tr("Reiniciar pantalla de inicio"),command=self.restart_setup)
        m.add_command(label=tr("Aviso de riesgo"),command=lambda:messagebox.showwarning(tr("Aviso de riesgo"),startup_setup.risk_text(),parent=self.root))
        m=tk.Menu(bar,**kw);bar.add_cascade(label=tr("Avanzado"),menu=m)
        m.add_command(label=tr("Consola de diagnóstico"),command=lambda:diag.open_console(self.root))
        m.add_command(label=tr("Permisos de hardware"),command=self.hardware_permissions)
        m.add_command(label=tr("Calibración guiada"),command=self.guided_calibration)
        m.add_separator()
        m.add_checkbutton(label=tr("Leer canción actual"),variable=self.media_read,command=self.media_preferences)
        m.add_checkbutton(label=tr("Portadas y caché en RAM"),variable=self.media_art,command=self.media_preferences)
        m.add_command(label=tr("Limpiar caché de portadas"),command=self.media_preferences)
        m.add_command(label=tr("Copiar informe de compatibilidad"),command=self.copy_compatibility)
        m.add_command(label=tr("Medir eventos de teclado"),command=self.measure_input_rate)
        m.add_command(label=tr("Activar servicio musical"),command=self.start_music_service)
        m.add_command(label=tr("Desactivar servicio musical"),command=self.stop_music_service)

    def build_header(self):
        h=tk.Frame(self.root,bg=PANEL);h.pack(fill="x")
        left=tk.Frame(h,bg=PANEL);left.pack(side="left",padx=(16,0),pady=4)
        word=tk.Frame(left,bg=PANEL);word.pack(side="left",padx=(0,6))
        label(word,"FURYTS61",18,FG,True,bg=PANEL).pack(anchor="w")
        line=tk.Frame(word,bg=PANEL);line.pack(fill="x")
        label(line,"UNO",10,ACCENT2,True,bg=PANEL).pack(side="left")
        label(line,"v"+VERSION,9,MUTED,bg=PANEL).pack(side="right")
        try:
            from PIL import Image, ImageTk
            with Image.open(ASSETS/"keyboard.png") as src:
                icon=src.convert("RGBA");icon.thumbnail((64,64))
                self.logo_icon=ImageTk.PhotoImage(icon)
                self.root.iconphoto(True,self.logo_icon)
        except (ImportError,OSError,tk.TclError):pass
        # Header media tile is independent of the RGB source or currently selected page.
        media=tk.Frame(h,bg=CARD,highlightbackground=LINE,highlightthickness=1)
        
        tk.Frame(media,bg=ACCENT,width=3).pack(side="left",fill="y")
        label(media,var=self.media_status,size=8,fg=ACCENT2,bold=True,bg=CARD).pack(side="right",padx=9)
        self.media_art_frame=tk.Frame(media,bg=CARD2,width=48,height=48)
        self.media_art_frame.pack(side="left",padx=(5,0),pady=4);self.media_art_frame.pack_propagate(False)
        self.media_art_label=tk.Label(self.media_art_frame,text="♫",bg=CARD2,fg=MUTED,font=(DISPLAY_FAMILY,17,"bold"))
        self.media_art_label.pack(fill="both",expand=True)
        text=tk.Frame(media,bg=CARD);text.pack(side="left",fill="both",expand=True,padx=10,pady=3)
        label(text,var=self.media_title,size=10,bold=True,bg=CARD,anchor="w",width=1).pack(fill="x")
        label(text,var=self.media_detail,size=8,fg=MUTED,bg=CARD,anchor="w",width=1).pack(fill="x")
        right=tk.Frame(h,bg=PANEL);right.pack(side="right",padx=10)
        button(right,"Conectar",self.connect,"accent",pady=6,padx=9).pack(side="right",padx=(6,0))
        button(right,"Tema",self.theme_picker,pady=6,padx=9).pack(side="right",padx=(6,0))
        button(right,"Consola",lambda:diag.open_console(self.root),pady=6,padx=9).pack(side="right",padx=(6,0))
        self.pill_lbl=tk.Label(right,textvariable=self.pill,bg=CARD,fg=MUTED,font=(DISPLAY_FAMILY,9,"bold"),padx=7,pady=6);self.pill_lbl.pack(side="right")
        tk.Label(right,textvariable=self.mode_display,bg=CARD2,fg=ACCENT2,font=(DISPLAY_FAMILY,9,"bold"),padx=6,pady=6,width=7).pack(side="right",padx=(0,5))
        media.pack(side="left",fill="both",expand=True,padx=(18,8),pady=8)
        tk.Frame(self.root,bg=ACCENT,height=2).pack(fill="x")

    def build_statusbar(self):
        s=tk.Frame(self.root,bg=PANEL);s.pack(fill="x",side="bottom")
        tk.Frame(s,bg=LINE,height=1).pack(fill="x")
        row=tk.Frame(s,bg=PANEL);row.pack(fill="x",padx=16,pady=5)
        button(row,"APLICAR AL TECLADO",self.apply,"accent",pady=5).pack(side="right")
        button(row,"Modo nativo",self.original,"normal",pady=5).pack(side="right",padx=8)
        check(row,"Aplicar en vivo",self.live,bg=PANEL).pack(side="right",padx=8)
        self.macro_stop_header=button(row,"■ Detener macro",self.stop_macro,"accent",pady=5)
        label(row,var=self.status,size=10,fg=ACCENT2,bg=PANEL,width=1,anchor="w").pack(side="left",fill="x",expand=True)

    def build_body(self):
        shell=tk.Frame(self.root,bg=BG);shell.pack(fill="both",expand=True,padx=10,pady=10)
        rail=tk.Frame(shell,bg=PANEL,width=166,highlightbackground=LINE,highlightthickness=1)
        rail.pack(side="left",fill="y",padx=(0,10));rail.pack_propagate(False)
        ident=tk.Frame(rail,bg=PANEL);ident.pack(fill="x",padx=12,pady=(15,13))
        label(ident,"FURYTS61",16,FG,True,bg=PANEL,anchor="w").pack(fill="x")
        label(ident,"UNO",11,ACCENT2,True,bg=PANEL,anchor="w").pack(fill="x")
        label(ident,"CONTROL CENTER",8,ACCENT2,bold=True,bg=PANEL,anchor="w").pack(fill="x")
        tk.Frame(rail,bg=LINE,height=1).pack(fill="x",padx=12,pady=(0,9))
        self.nav={}
        for name,icon in zip(self.PAGES,("⌂","◈","♫","✦","↻","◉","⌖")):
            row=tk.Frame(rail,bg=PANEL);row.pack(fill="x",pady=2)
            marker=tk.Frame(row,bg=PANEL,width=4);marker.pack(side="left",fill="y")
            tab=tk.Label(row,text=icon+"  "+tr(name),font=(DISPLAY_FAMILY,10,"bold"),
                         fg=MUTED,bg=PANEL,anchor="w",justify="left",wraplength=145,padx=9,pady=9,cursor="hand2")
            tab.pack(side="left",fill="x",expand=True)
            tab.bind("<Button-1>",lambda e,n=name:self.show_page(n))
            self.nav[name]=(tab,marker)
        bottom=tk.Frame(rail,bg=PANEL);bottom.pack(side="bottom",fill="x",padx=10,pady=12)
        tk.Frame(bottom,bg=LINE,height=1).pack(fill="x",pady=(0,9))
        button(bottom,"Exportar perfil…",self.export,size=8,padx=3,pady=7).pack(fill="x",pady=2)
        button(bottom,"Cargar perfil…",self.load,size=8,padx=3,pady=7).pack(fill="x",pady=2)
        body=tk.Frame(shell,bg=BG);body.pack(side="right",fill="both",expand=True)
        body.columnconfigure(0,weight=1);body.rowconfigure(0,weight=1,minsize=190)
        self.editor_surface,kb,head=card(body,"Teclado");self.editor_surface.grid(row=0,column=0,sticky="nsew")
        self.home=tk.Frame(body,bg=BG)
        self.build_home(self.home)
        label(head,var=self.sel_text,size=9,fg=MUTED,bg=CARD).pack(side="left",padx=16)
        bf=tk.Frame(head,bg=CARD,width=260,height=44);bf.pack(side="right");bf.pack_propagate(False)
        slider(bf,"Brillo",self.brightness,0,100,self.changed,"{} %").pack(fill="both")
        check(head,"Mostrar índices",self.show_idx).pack(side="right",padx=8)
        self.focus_button=button(head,"Más herramientas",self.toggle_paint_focus,size=9,padx=8,pady=5)
        self.focus_button.pack(side="right",padx=6)
        self.paint_bar=tk.Frame(kb,bg=CARD)
        self.paint_bar.pack(fill="x",pady=(0,4))
        self.focus_swatches=[]
        for n,var,command in ((0,self.brush,self.choose_brush),(1,self.brush2,self.choose_brush2)):
            b=tk.Button(self.paint_bar,text=f"{'AB'[n]}  {var.get().upper()}",command=command,bg=var.get(),fg=contrast_text(var.get()),
                        activebackground=var.get(),activeforeground=contrast_text(var.get()),relief="flat",cursor="hand2",padx=7,pady=5)
            b.pack(side="left",padx=(0,4));self.focus_swatches.append(b)
        for key,name,hot in self.TOOLS:
            t=tk.Radiobutton(self.paint_bar,text=tr(name),variable=self.tool,value=key,indicatoron=0,bg=CARD2,fg=FG,selectcolor=mix(CARD2,ACCENT,.36),
                activebackground=HOVER,activeforeground=FG,relief="flat",bd=0,padx=5,pady=5,cursor="hand2")
            t.pack(side="left",padx=2)
        button(self.paint_bar,"↶",self.undo,size=12,padx=8,pady=3).pack(side="right",padx=2)
        button(self.paint_bar,"↷",self.redo,size=12,padx=8,pady=3).pack(side="right",padx=2)
        
        self.cv=tk.Canvas(kb,bg=CANVAS_BG,highlightthickness=0);self.cv.pack(fill="both",expand=True,pady=(4,0))
        self.paint_quick=tk.Frame(kb,bg=CARD)
        self.paint_quick.pack(fill="x",pady=(6,0))
        label(self.paint_quick,"Paleta",9,MUTED,bg=CARD).pack(side="left",padx=(0,6))
        for c in self.SWATCHES:
            sw=tk.Frame(self.paint_quick,bg=c,width=22,height=23,highlightthickness=1,highlightbackground=LINE,cursor="hand2")
            sw.pack(side="left",padx=2);sw.pack_propagate(False)
            sw.bind("<Button-1>",lambda e,c=c:self.set_brush(c))
            sw.bind("<Button-3>",lambda e,c=c:self.set_brush2(c))
        button(self.paint_quick,"Pintar selección",self.paint_selection,"accent",size=9,padx=8,pady=4).pack(side="right",padx=2)
        button(self.paint_quick,"Todas",self.select_all,size=9,padx=8,pady=4).pack(side="right",padx=2)
        cv=self.cv
        cv.bind("<Configure>",self.layout_keys);cv.bind("<Button-1>",self.on_press);cv.bind("<B1-Motion>",self.on_drag)
        cv.bind("<ButtonRelease-1>",self.on_release);cv.bind("<Button-3>",self.on_pick);cv.bind("<Motion>",self.on_motion);cv.bind("<Leave>",self.on_leave)
        self.stage=stage=tk.Frame(body,bg=BG,height=300);stage.grid(row=1,column=0,sticky="ew",pady=(10,0));stage.pack_propagate(False)
        self.pages={name:tk.Frame(stage,bg=BG) for name in self.EDITOR_PAGES}
        self.page_paint(self.pages["Iluminación"]);self.page_music(self.pages["Música"])
        self.page_gamer(self.pages["Gamer"]);self.page_macros(self.pages["Macros y AFK"]);self.page_native(self.pages["Efectos nativos"]);self.page_calib(self.pages["Calibración"])
        self.update_cursor()
        for n in self.EDITOR_PAGES:self.pages[n].pack(fill="both",expand=True)   # medir lo que necesita cada pestaña
        self.root.update_idletasks()
        self.page_heights={n:f.winfo_reqheight()+2 for n,f in self.pages.items()}
        stage.configure(height=self.page_heights["Iluminación"])
        for f in self.pages.values():f.pack_forget()

    # Dashboard is separate from the full-size editable LED canvas.
    def build_home(self,page):
        page.columnconfigure(0,weight=1);page.rowconfigure(1,weight=1)
        title=tk.Frame(page,bg=BG);title.grid(row=0,column=0,sticky="ew",pady=(0,12))
        label(title,"Centro de control",21,FG,True,bg=BG).pack(side="left")
        label(title,"FuryTS61 UNO  /  v"+VERSION,9,MUTED,bg=BG).pack(side="right")
        button(title,"Reiniciar pantalla de inicio",self.restart_setup,size=8,padx=8,pady=5).pack(side="right",padx=9)
        content=tk.Frame(page,bg=BG);content.grid(row=1,column=0,sticky="nsew")
        content.columnconfigure(0,weight=5,uniform="main")
        content.columnconfigure(1,weight=3,uniform="main")
        content.rowconfigure(0,weight=1)
        # Product hero with an original angled frame and interactive navigation.
        hero=tk.Frame(content,bg=CARD,highlightbackground=LINE,highlightthickness=1)
        hero.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        hero.rowconfigure(1,weight=1);hero.columnconfigure(0,weight=1)
        heading=tk.Frame(hero,bg=CARD);heading.grid(row=0,column=0,sticky="ew",padx=20,pady=(16,5))
        titleline=tk.Frame(heading,bg=CARD);titleline.pack(fill="x")
        label(titleline,"FURYCUBE TS61",22,FG,True,bg=CARD).pack(side="left")
        label(titleline,"60%",10,ACCENT2,True,bg=CARD).pack(side="right")
        model_line=tk.Frame(heading,bg=CARD);model_line.pack(fill="x",pady=(0,3))
        label(model_line,"RFG61  /  USB HID",10,MUTED,bg=CARD).pack(side="left")
        cb=self.combo(model_line,self.product_variant,startup_setup.VARIANTS,width=8)
        cb.pack(side="right");cb.bind("<<ComboboxSelected>>",self.keyboard_variant_changed,add="+")
        label(model_line,"Color del teclado",8,MUTED,bg=CARD).pack(side="right",padx=5)
        self.product_canvas=tk.Canvas(hero,bg=CARD,highlightthickness=0,height=194)
        self.product_canvas.grid(row=1,column=0,sticky="nsew",padx=12,pady=(0,5))
        self.product_canvas.bind("<Configure>",self.draw_product)
        self.product_source=None;self.product_photo=None;self.product_size=None
        self.load_product_image()
        foot=tk.Frame(hero,bg=CARD);foot.grid(row=2,column=0,sticky="ew",padx=20,pady=(0,15))
        button(foot,"Editar iluminación",lambda:self.show_page("Iluminación"),"accent",pady=8).pack(side="left")
        button(foot,"Calibrar teclado",lambda:self.show_page("Calibración"),pady=8).pack(side="left",padx=7)
        # Status stack: values are app state or the last confirmed HID response, never fabricated telemetry.
        monitor=tk.Frame(content,bg=CARD,highlightbackground=LINE,highlightthickness=1)
        monitor.grid(row=0,column=1,sticky="nsew",padx=(8,0))
        inner=tk.Frame(monitor,bg=CARD,padx=16,pady=14);inner.pack(fill="both",expand=True)
        label(inner,"Estado del teclado",14,FG,True,bg=CARD).pack(anchor="w",pady=(0,7))
        self.home_connection=label(inner,var=self.pill,size=11,fg=MUTED,bold=True,bg=CARD)
        self.home_connection.pack(anchor="w",fill="x")
        label(inner,var=self.firmware_text,size=9,fg=MUTED,bg=CARD,wraplength=265,justify="left").pack(anchor="w")
        self.home_warning=tk.StringVar(value="")
        self.home_warning_label=label(inner,var=self.home_warning,size=9,fg=BAD,bg=CARD,wraplength=265,justify="left",anchor="w")
        self.update_presence()
        tk.Frame(inner,bg=LINE,height=1).pack(fill="x",pady=8)
        stats=tk.Frame(inner,bg=CARD);stats.pack(fill="x")
        for c in (0,1):stats.columnconfigure(c,weight=1,uniform="s")
        for col,title,var in ((0,"Modo de la app",self.mode_display),(1,"FPS máximos",self.fps)):
            frame=tk.Frame(stats,bg=CARD2,padx=10,pady=7)
            frame.grid(row=0,column=col,sticky="nsew",padx=(0,4) if col==0 else (4,0))
            label(frame,title,9,MUTED,bg=CARD2).pack(anchor="w")
            label(frame,var=var,size=18,fg=FG,bold=True,bg=CARD2,family=DISPLAY_FAMILY).pack(anchor="w")
        self.dashboard_effect=tk.StringVar(value="")
        self.dashboard_fps=tk.StringVar(value="")
        label(inner,var=self.dashboard_effect,size=10,fg=FG,bg=CARD,anchor="w",wraplength=260,justify="left").pack(fill="x",pady=(8,0))
        label(inner,var=self.dashboard_fps,size=9,fg=MUTED,bg=CARD,anchor="w").pack(fill="x")
        slider(inner,"Brillo",self.brightness,0,100,self.changed,"{} %").pack(fill="x",pady=(8,4))
        label(inner,"Paleta activa",9,MUTED,bg=CARD).pack(anchor="w")
        sw=tk.Frame(inner,bg=CARD);sw.pack(fill="x",pady=(3,0));self.home_colors=[]
        for n in range(15):
            sw.columnconfigure(n,weight=1,uniform="c")
            f=tk.Frame(sw,bg=CARD2,height=13,width=8);f.grid(row=0,column=n,sticky="ew",padx=1);self.home_colors.append(f)
        # Direct access cards with one purpose each.
        actions=tk.Frame(page,bg=BG);actions.grid(row=2,column=0,sticky="ew",pady=(14,0))
        for col,(title,cta,target) in enumerate((
            ("Iluminación","Abrir editor","Iluminación"),
            ("Música","Abrir visualizador","Música"),
            ("Gamer","Abrir Gamer","Gamer"))):
            actions.columnconfigure(col,weight=1,uniform="shortcut")
            panel=tk.Frame(actions,bg=CARD,highlightbackground=LINE,highlightthickness=1,padx=12,pady=10)
            panel.grid(row=0,column=col,sticky="nsew",padx=(0,7) if col==0 else (7,0) if col==2 else 7)
            label(panel,title,13,FG,True,bg=CARD,family=DISPLAY_FAMILY).pack(anchor="w")
            # Keep count localization independent from the effect lists.
            detail=(tr("61 teclas · RGB individual") if col==0 else tr("{n} visualizadores",n=len(STYLES)) if col==1 else tr("{n} efectos reactivos",n=len(GAME_STYLES)))
            label(panel,detail,9,MUTED,bg=CARD).pack(anchor="w",pady=(0,7))
            button(panel,cta,lambda n=target:self.show_page(n),size=9,pady=5).pack(fill="x")
        self.update_dashboard()

    def load_product_image(self):
        self.product_source=None;self.product_photo=None;self.product_size=None
        try:self.product_source=startup_setup.product_image(ASSETS,self.product_variant.get())
        except (ImportError,OSError,ValueError):pass
        self.draw_product()

    def keyboard_variant_changed(self,*_):
        try:startup_setup.set_keyboard_color(CONFIG,self.product_variant.get())
        except (OSError,ValueError) as exc:self.set_status(str(exc))
        self.load_product_image()

    def restart_setup(self):
        if not messagebox.askyesno(tr("Reiniciar pantalla de inicio"),
            tr("Volverás a configurar el idioma, color del teclado y tema. Tus perfiles y mapa RGB se conservarán. ¿Continuar?"),parent=self.root):return
        try:startup_setup.reset(CONFIG)
        except OSError as exc:self.set_status(str(exc));return
        self.close(restart=True)

    def update_presence(self):
        if not hasattr(self,"home_warning"):return
        present=self.presence.value
        previous=self.previous_presence;self.previous_presence=present
        if not self.demo and previous is False and present is True:self.reconnect_pending=True
        if self.reconnect_pending and present is True and self.future is None and not self.calibrating:
            self.reconnect_pending=False;self.connect()
        if self.demo:message=""
        elif present is False and not (self.protocol_ready and time.monotonic()-self.connected_at<2.5):
            if self.protocol_ready:
                self.protocol_ready=False;self.last_sent=None;self.firmware=hw.Report("absent");self.firmware_text.set(tr(self.firmware.message))
                if self.mode.get()=="Música":self.resume_profile=self.profile();self.reconnect_pending=True
                self.stop_audio(False)
                self.pill.set(tr("○  Sin conexión"));self.pill_lbl.config(fg=MUTED);self.home_connection.config(fg=MUTED)
            message=tr("Tu teclado no está conectado. Conéctalo para obtener todas las funciones de esta app no oficial.")
        elif self.protocol_ready:message=""
        elif present is True:message=tr("Teclado detectado. Pulsa Conectar para verificar la compatibilidad.")
        else:message=tr("Comprobando conexión del teclado…")
        if self.home_warning.get()!=message:self.home_warning.set(message)
        if message and not self.home_warning_label.winfo_manager():
            self.home_warning_label.pack(fill="x",pady=(4,2),after=self.home_connection)
        elif not message and self.home_warning_label.winfo_manager():self.home_warning_label.pack_forget()

    def draw_product(self,event=None):
        cv=self.product_canvas;w=max(1,cv.winfo_width());h=max(1,cv.winfo_height())
        cv.delete("all")
        if w<50 or h<50:return
        # Own geometric design: quiet blueprint frame behind the product.
        edge=mix(CARD,ACCENT,.20)
        cv.create_polygon(14,32,46,6,w-16,6,w-16,h-27,w-42,h-6,14,h-6,fill=CANVAS_BG,outline=edge,width=1)
        cv.create_line(14,32,46,6,112,6,fill=ACCENT,width=2)
        cv.create_line(w-78,h-6,w-42,h-6,w-16,h-27,fill=ACCENT2,width=2)
        for row in range(26,h-15,26):
            cv.create_line(27,row,w-27,row,fill=mix(CANVAS_BG,LINE,.28))
        if self.product_source is not None:
            try:
                from PIL import Image, ImageTk
                im=self.product_source
                scale=min((w-60)/im.width,(h-38)/im.height)
                dims=(max(1,round(im.width*scale)),max(1,round(im.height*scale)))
                if dims!=self.product_size or self.product_photo is None:
                    self.product_photo=ImageTk.PhotoImage(im.resize(dims,Image.Resampling.LANCZOS),master=self.root)
                    self.product_size=dims
                cv.create_image(w/2,h/2,image=self.product_photo)
                return
            except (ImportError,OSError,ValueError,tk.TclError):pass
        # Low-dependency fallback: original keyboard schematic, not another product photo.
        u=min((w-66)/15,(h-44)/5);x0=(w-15*u)/2;y0=(h-5*u)/2
        if u<=0:return
        black=self.product_variant.get()=="Negro"
        cv.create_rectangle(x0-4,y0-4,x0+15*u+4,y0+5*u+4,fill="#202126" if black else "#e4dccb",outline=LINE)
        for i,(row,_,_,width) in enumerate(KEYS):
            x=x0+sum(ww for rr,_,_,ww in KEYS[:i] if rr==row)*u;y=y0+row*u
            cv.create_rectangle(x+2,y+2,x+width*u-2,y+u-2,fill="#34343c" if black else "#f0eade",outline=hexcolor(hsv(i/61,.8,.85)))

    def update_dashboard(self):
        if not hasattr(self,"dashboard_effect"):return
        mode=self.mode.get()
        self.dashboard_effect.set(tr("Efecto: {name}",name=tr(self.style_name.get() if mode=="Música" else self.game_style.get() if mode=="Gamer" else "Perfil del editor")))
        self.dashboard_fps.set(tr("Enviados: {n:.0f} FPS",n=self.sent_fps) if mode in ("Música","Gamer") and self.sent_fps is not None else tr("Sin animación en curso") if mode=="Editor" else tr("Midiendo FPS…"))
        palette=self.live_preview or self.palette
        for n,sw in enumerate(self.home_colors):
            if palette:
                value=palette[round(n*(len(palette)-1)/max(1,len(self.home_colors)-1))]
                sw.config(bg=shade(value,self.brightness.get()/100))

    def combo(self,p,var,values,**kw):
        # UI selection is translated, but the bound profile value remains canonical.
        keys=[str(v) for v in values]
        display=tk.StringVar(value=tr(var.get()))
        cb=ttk.Combobox(p,textvariable=display,values=[tr(k) for k in keys],state="readonly",**kw)
        def change(_event):
            n=cb.current()
            if 0<=n<len(keys):var.set(keys[n])
            self.cv.focus_set()
        var.trace_add("write",lambda *_:display.set(tr(var.get())))
        cb.bind("<<ComboboxSelected>>",change,add="+");return cb

    # ── Página: Iluminación ──
    def page_paint(self,page):
        for c,w in enumerate((3,5,4,4)):page.columnconfigure(c,weight=w,uniform="p")
        page.rowconfigure(0,weight=1)
        o,box,_=card(page,"Herramientas");o.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        for key,name,hot in self.TOOLS:toggle(box,f"{tr(name)} ({hot})",self.tool,key).pack(fill="x",pady=1)
        r=tk.Frame(box,bg=CARD);r.pack(fill="x",pady=(8,0))
        button(r,"↶ Deshacer",self.undo,size=9,padx=6).pack(side="left",expand=True,fill="x",padx=(0,3))
        button(r,"↷ Rehacer",self.redo,size=9,padx=6).pack(side="left",expand=True,fill="x",padx=(3,0))
        # Color
        o,box,_=card(page,"Color");o.grid(row=0,column=1,sticky="nsew",padx=4)
        top=tk.Frame(box,bg=CARD);top.pack(fill="x")
        self.sw=tk.Frame(top,bg=self.brush.get(),width=62,height=48,cursor="hand2",highlightbackground=LINE,highlightthickness=1)
        self.sw.pack(side="left");self.sw.pack_propagate(False);self.sw.bind("<Button-1>",lambda e:self.choose_brush())
        side=tk.Frame(top,bg=CARD);side.pack(side="left",fill="both",expand=True,padx=(12,0))
        ent=tk.Entry(side,textvariable=self.hexvar,width=9,bg=CARD2,fg=FG,insertbackground=FG,relief="flat",highlightthickness=1,
            highlightbackground=LINE,highlightcolor=ACCENT,font=("TkFixedFont",11));ent.pack(anchor="w",ipady=4)
        ent.bind("<Return>",self.hex_entered);ent.bind("<FocusOut>",self.hex_entered)
        br=tk.Frame(side,bg=CARD);br.pack(anchor="w",pady=(8,0))
        label(br,"Color B",9,MUTED,bg=CARD).pack(side="left")
        self.sw2=tk.Frame(br,bg=self.brush2.get(),width=34,height=20,cursor="hand2",highlightbackground=LINE,highlightthickness=1)
        self.sw2.pack(side="left",padx=8);self.sw2.pack_propagate(False);self.sw2.bind("<Button-1>",lambda e:self.choose_brush2())
        label(br,"(degradado / ajedrez)",8,MUTED,bg=CARD).pack(side="left")
        button(box,"Rueda de color",self.choose_brush,pady=4).pack(fill="x",pady=(5,0))
        r1=tk.Frame(box,bg=CARD);r1.pack(fill="x",pady=(5,0));label(r1,"Recientes",8,MUTED,bg=CARD,anchor="w").grid(row=0,column=0,columnspan=10,sticky="w")
        for n in range(10):
            f=tk.Frame(r1,bg=CARD2,width=18,height=18,cursor="hand2",highlightbackground=LINE,highlightthickness=1);f.grid(row=1,column=n,padx=1,pady=1);f.pack_propagate(False)
            f.bind("<Button-1>",lambda e,n=n:self.use_recent(n));f.bind("<Button-3>",lambda e,n=n:self.use_recent(n,True));self.recent_sw.append(f)
        r2=tk.Frame(box,bg=CARD);r2.pack(fill="x",pady=(4,0));label(r2,"Paleta",8,MUTED,bg=CARD,anchor="w").grid(row=0,column=0,columnspan=8,sticky="w")
        for n,c in enumerate(self.SWATCHES):
            f=tk.Frame(r2,bg=c,width=14,height=18,cursor="hand2",highlightbackground=LINE,highlightthickness=1);f.grid(row=1+n//8,column=n%8,padx=1,pady=1);f.pack_propagate(False)
            f.bind("<Button-1>",lambda e,c=c:self.set_brush(c));f.bind("<Button-3>",lambda e,c=c:self.set_brush2(c))
        # Selección
        o,box,_=card(page,"Selección");o.grid(row=0,column=2,sticky="nsew",padx=4)
        g=tk.Frame(box,bg=CARD);g.pack(fill="x");g.columnconfigure((0,1),weight=1,uniform="s")
        items=(("Todas",self.select_all),("Ninguna",self.clear_sel),("Invertir",self.invert_sel),("Fila",self.sel_row),("Columna",self.sel_col),
            ("Letras",lambda:self.sel_where(lambda i,r,c,k:len(k)==1 and k.isalpha())),
            ("Números",lambda:self.sel_where(lambda i,r,c,k:len(k)==1 and k.isdigit())),
            ("Modificadores",lambda:self.sel_where(lambda i,r,c,k:k in self.MODS)),
            ("WASD",lambda:self.sel_where(lambda i,r,c,k:k in ("W","A","S","D"))))
        for n,(t,cmd) in enumerate(items):button(g,t,cmd,size=9,padx=6,pady=4).grid(row=n//2,column=n%2,sticky="ew",padx=2,pady=2)
        button(box,"Pintar selección",self.paint_selection,"accent").pack(fill="x",pady=(8,0))
        label(box,"Ctrl o Shift suma teclas · arrastra con Selección para marcar varias",8,MUTED,bg=CARD,wraplength=250,justify="left").pack(anchor="w",pady=(6,0))
        # Patrones
        o,box,_=card(page,"Patrones y degradados");o.grid(row=0,column=3,sticky="nsew",padx=(4,0))
        label(box,"Degradado",9,MUTED,bg=CARD).pack(anchor="w")
        r=tk.Frame(box,bg=CARD);r.pack(fill="x",pady=(2,4));r.columnconfigure((0,1),weight=1,uniform="g")
        self.combo(r,self.grad_name,list(GRADIENTS)+["Color A → B"],width=8).grid(row=0,column=0,sticky="ew",padx=(0,3))
        self.combo(r,self.grad_dir,("Horizontal","Vertical","Diagonal","Radial"),width=8).grid(row=0,column=1,sticky="ew",padx=(3,0))
        button(box,"Aplicar degradado",self.do_gradient).pack(fill="x")
        label(box,"Patrones",9,MUTED,bg=CARD).pack(anchor="w",pady=(10,2))
        g=tk.Frame(box,bg=CARD);g.pack(fill="x");g.columnconfigure((0,1),weight=1,uniform="q")
        for n,(t,k) in enumerate((("Ajedrez A/B","chess"),("Uniforme","solid"),("Aleatorio","random"),("Apagar","off"))):
            button(g,t,lambda k=k:self.preset(k),size=9,padx=6,pady=5).grid(row=n//2,column=n%2,sticky="ew",padx=2,pady=2)
        label(box,"Con 2 o más teclas marcadas solo se cambian esas; si no, todo el teclado.",8,MUTED,bg=CARD,wraplength=250,justify="left").pack(anchor="w",pady=(8,0))

    # ── Página: Música ──
    def page_music(self,page):
        for c in range(3):page.columnconfigure(c,weight=1,uniform="m")
        page.rowconfigure(0,weight=1)
        o,box,_=card(page,"Efectos");o.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        tf=tk.Frame(box,bg=CARD);tf.pack(fill="both",expand=True)
        self.tree=ttk.Treeview(tf,show="tree",selectmode="browse",style="Fury.Treeview",height=7)
        sb=ttk.Scrollbar(tf,orient="vertical",command=self.tree.yview);self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right",fill="y");self.tree.pack(side="left",fill="both",expand=True)
        for cat in CATEGORIES:
            names=[n for n,(c,f) in STYLES.items() if c==cat]
            self.tree.insert("","end",iid="cat:"+cat,text=f"{tr(cat)}   ({len(names)})",open=False)
            for n in names:self.tree.insert("cat:"+cat,"end",iid="st:"+n,text=tr(n))
        self.tree.bind("<<TreeviewSelect>>",self.on_tree);self.tree.bind("<Double-1>",self.on_tree_double)
        label(box,var=self.style_info,size=9,fg=MUTED,bg=CARD).pack(anchor="w",pady=(6,0))
        slider(box,"Fluidez RGB",self.music_smooth,0,100,self.request_save,"{} %").pack(fill="x",pady=(4,0))
        o,box,_=card(page,"Reproducción");o.grid(row=0,column=1,sticky="nsew",padx=4)
        r=tk.Frame(box,bg=CARD);r.pack(fill="x")
        button(r,"▶  Iniciar",self.start_audio,"accent").pack(side="left",expand=True,fill="x",padx=(0,4))
        button(r,"■  Detener",lambda:self.stop_audio(True)).pack(side="left",expand=True,fill="x",padx=(4,0))
        fr=tk.Frame(box,bg=CARD);fr.pack(fill="x",pady=(8,0));label(fr,"FPS máximos",9,MUTED,bg=CARD).pack(side="left")
        cb=self.combo(fr,self.fps,FPS_OPTIONS,width=5);cb.pack(side="left",padx=8);cb.bind("<<ComboboxSelected>>",self.fps_changed,add="+")
        label(box,"60 FPS recomendado · 120 avanzado",8,MUTED,bg=CARD).pack(anchor="w")
        slider(box,"Sensibilidad",self.sens,25,300,self.request_save,"{} %").pack(fill="x",pady=(8,0))
        slider(box,"Velocidad",self.speed,25,200,self.request_save,"{} %").pack(fill="x")
        check(box,"Cambiar de efecto automáticamente",self.auto_cycle,self.request_save).pack(anchor="w",pady=(6,0))
        slider(box,"Cambiar cada",self.cycle_secs,5,120,self.request_save,"{} s").pack(fill="x")
        if not self.demo:check(box,"Seguir al cerrar la ventana",self.keep_audio,self.request_save).pack(anchor="w",pady=(5,0))
        o,box,_=card(page,"Colores del audio");o.grid(row=0,column=2,sticky="nsew",padx=(4,0))
        g=tk.Frame(box,bg=CARD);g.pack(fill="x");g.columnconfigure((0,1),weight=1,uniform="c")
        for n,name in enumerate(("Graves","Medios","Agudos","Pulso")):
            b=tk.Button(g,text=tr(name),command=lambda n=n:self.choose_audio_color(n),relief="flat",bd=0,pady=10,cursor="hand2",highlightthickness=0,font=(DISPLAY_FAMILY,10,"bold"))
            b.grid(row=n//2,column=n%2,sticky="ew",padx=2,pady=2);self.audio_btns.append(b)
        label(box,"Paletas",9,MUTED,bg=CARD).pack(anchor="w",pady=(10,2))
        g=tk.Frame(box,bg=CARD);g.pack(fill="x");g.columnconfigure((0,1,2),weight=1,uniform="p")
        for n,name in enumerate(AUDIO_PALETTES):
            button(g,name,lambda name=name:self.set_audio_palette(name),size=9,padx=4,pady=5).grid(row=n//3,column=n%3,sticky="ew",padx=2,pady=2)

        label(box,"Origen de los colores",9,MUTED,bg=CARD).pack(anchor="w",pady=(5,2))
        cb=self.combo(box,self.audio_source,SOURCES,width=25);cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>",self.music_source_changed,add="+")
        label(box,var=self.song_source_label,size=8,fg=MUTED,bg=CARD).pack(anchor="w",pady=(2,0))

    # ── Página: Gamer ──
    def page_gamer(self,page):
        for c in range(3):page.columnconfigure(c,weight=1,uniform="game")
        page.rowconfigure(0,weight=1)
        o,box,_=card(page,"Efectos reactivos");o.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        # Scrollable effects instead of a 14-row wall of buttons.
        g=tk.Frame(box,bg=CARD);g.pack(fill="both",expand=True)
        scroll=ttk.Scrollbar(g,orient="vertical");scroll.pack(side="right",fill="y")
        self.game_list=tk.Listbox(g,height=8,exportselection=False,activestyle="none",
            bg=CARD2,fg=FG,selectbackground=ACCENT,selectforeground=contrast_text(ACCENT),
            relief="flat",borderwidth=0,highlightthickness=1,highlightbackground=LINE,
            yscrollcommand=scroll.set)
        self.game_list.pack(side="left",fill="both",expand=True);scroll.config(command=self.game_list.yview)
        for name in GAME_STYLES:self.game_list.insert("end",tr(name))
        self.game_list.bind("<<ListboxSelect>>",self.choose_game_style)
        self.game_style.trace_add("write",lambda *_:self.sync_game_style())
        self.game_list.selection_set(0)
        button(box,"Personalizar FNF",self.configure_fnf,"accent",pady=5).pack(fill="x",pady=(6,0))
        label(box,var=self.fnf_summary,size=9,fg=MUTED,bg=CARD).pack(anchor="w",pady=(3,0))
        self.update_fnf_summary()
        o,box,_=card(page,"Reproducción");o.grid(row=0,column=1,sticky="nsew",padx=4)
        r=tk.Frame(box,bg=CARD);r.pack(fill="x")
        button(r,"▶  Iniciar",self.start_gamer,"accent").pack(side="left",expand=True,fill="x",padx=(0,4))
        button(r,"■  Detener",lambda:self.stop_audio(True)).pack(side="left",expand=True,fill="x",padx=(4,0))
        fr=tk.Frame(box,bg=CARD);fr.pack(fill="x",pady=(8,0));label(fr,"FPS máximos",9,MUTED,bg=CARD).pack(side="left")
        cb=self.combo(fr,self.fps,FPS_OPTIONS,width=5);cb.pack(side="left",padx=8);cb.bind("<<ComboboxSelected>>",self.fps_changed,add="+")
        label(box,"60 FPS recomendado · 120 avanzado",8,MUTED,bg=CARD).pack(anchor="w")
        slider(box,"Duración del efecto",self.game_duration,100,2000,self.request_save,"{} ms").pack(fill="x",pady=(6,0))
        slider(box,"Fluidez del desvanecimiento",self.game_smooth,0,100,self.request_save,"{} %").pack(fill="x")
        slider(box,"Fondo del editor",self.game_ambient,0,100,self.request_save,"{} %").pack(fill="x")
        if not self.demo:check(box,"Seguir Gamer al cerrar",self.keep_game,self.request_save).pack(anchor="w",pady=(5,0))
        label(box,"Detén Gamer para dejar de escuchar el TS61.",9,MUTED,bg=CARD,wraplength=250,justify="left").pack(anchor="w",pady=(6,0))
        o,box,_=card(page,"Colores reactivos");o.grid(row=0,column=2,sticky="nsew",padx=(4,0))
        for n,name in enumerate(("Color A","Color B")):
            b=tk.Button(box,text=tr(name),command=lambda n=n:self.choose_game_color(n),relief="flat",bd=0,pady=9,cursor="hand2")
            b.pack(fill="x",pady=3);self.game_buttons.append(b)
        label(box,"Origen de los colores",9,MUTED,bg=CARD).pack(anchor="w",pady=(5,2))
        cb=self.combo(box,self.game_source,SOURCES,width=24);cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>",self.gamer_source_changed,add="+")
        label(box,var=self.game_source_label,size=8,fg=MUTED,bg=CARD,wraplength=270,justify="left").pack(anchor="w",pady=(3,0))
        label(box,"Solo se usan pulsaciones del TS61 para iluminar. No se guardan ni se transmiten.",8,MUTED,bg=CARD,wraplength=270,justify="left").pack(anchor="w",pady=(6,0))
        button(box,"Sonidos del teclado",self.sound_settings,pady=5).pack(fill="x",pady=(6,0))
        if self.demo:label(box,"Demo: haz clic en las teclas de la vista previa.",9,ACCENT2,bg=CARD,wraplength=270).pack(anchor="w",pady=(6,0))

    def page_macros(self,page):
        for c in range(2):page.columnconfigure(c,weight=1,uniform="macro")
        page.rowconfigure(0,weight=1)
        o,box,_=card(page,"Secuencia de teclas");o.grid(row=0,column=0,sticky="nsew",padx=(0,5))
        label(box,"Escribe teclas separadas por comas y combinaciones con +.",9,MUTED,bg=CARD,wraplength=340,justify="left").pack(anchor="w")
        entry=tk.Entry(box,textvariable=self.macro_sequence,bg=CARD2,fg=FG,insertbackground=FG,relief="flat",bd=6)
        entry.pack(fill="x",pady=(6,4))
        r=tk.Frame(box,bg=CARD);r.pack(fill="x")
        button(r,"WASD ↻",self.macro_wasd,size=9).pack(side="left",padx=(0,4))
        button(r,"Ctrl + S",lambda:self.macro_preset("CTRL+S"),size=9).pack(side="left")
        slider(box,"Tiempo pulsado",self.macro_hold,50,5000,self.request_save,"{} ms").pack(fill="x",pady=(5,0))
        slider(box,"Pausa entre pulsaciones",self.macro_gap,50,5000,self.request_save,"{} ms").pack(fill="x")
        check(box,"Repetir hasta detener",self.macro_repeat,self.request_save).pack(anchor="w")
        o,box,_=card(page,"Control de macros");o.grid(row=0,column=1,sticky="nsew",padx=(5,0))
        label(box,var=self.macro_status,size=15,bold=True,fg=ACCENT2,bg=CARD,wraplength=345,justify="left").pack(anchor="w",pady=(2,8))
        self.macro_start_button=button(box,"▶ Iniciar macro",self.start_macro,"accent")
        self.macro_start_button.pack(fill="x",pady=(0,4))
        button(box,"■ Detener macro",self.stop_macro).pack(fill="x")
        label(box,"Cambia a la aplicación de destino durante la cuenta regresiva. Regresa a esta ventana para detener la macro; cerrar UNO también la detiene.",9,MUTED,bg=CARD,wraplength=350,justify="left").pack(anchor="w",pady=(7,0))
        label(box,"Solo en aplicaciones donde esté permitido. No se graban pulsaciones.",8,MUTED,bg=CARD,wraplength=350,justify="left").pack(anchor="w",pady=(5,0))
        if self.demo:label(box,"Modo demostración: no se envían teclas reales.",8,ACCENT2,bg=CARD,wraplength=350).pack(anchor="w")
        entry.bind("<FocusOut>",lambda e:self.request_save())

    def macro_wasd(self):
        self.macro_sequence.set("W, A, S, D");self.macro_repeat.set(True);self.request_save()

    def macro_preset(self,text):
        self.macro_sequence.set(text);self.macro_repeat.set(False);self.request_save()

    def macro_profile(self):
        try:
            self.macro_config=macro_settings(dict(macro_sequence=self.macro_sequence.get(),macro_hold=self.macro_hold.get(),
                                                macro_gap=self.macro_gap.get(),macro_repeat=self.macro_repeat.get()))
        except (ValueError,tk.TclError):pass
        return self.macro_config.copy()

    def load_macro_profile(self,obj):
        try:settings=macro_settings(obj)
        except ValueError:settings=MACRO_DEFAULT.copy()
        self.macro_config=settings
        self.macro_sequence.set(settings["macro_sequence"]);self.macro_hold.set(settings["macro_hold"])
        self.macro_gap.set(settings["macro_gap"]);self.macro_repeat.set(settings["macro_repeat"])

    def start_macro(self):
        diag.record("Macro start requested (sequence excluded)")
        try:
            settings=macro_settings(dict(macro_sequence=self.macro_sequence.get(),macro_hold=self.macro_hold.get(),
                                         macro_gap=self.macro_gap.get(),macro_repeat=self.macro_repeat.get()))
        except ValueError as exc:
            messagebox.showerror(tr("Macros y AFK"),tr(str(exc)),parent=self.root);return
        if self.macro_runner.running:return
        if not self.demo and not messagebox.askyesno(tr("Macros y AFK"),tr("Se enviarán teclas a la ventana activa tras 3 segundos. ¿Iniciar?"),parent=self.root):return
        self.macro_guard.clear()
        try:self.macro_runner.start(settings,start_guard=None if self.demo else self.macro_guard)
        except (ValueError,RuntimeError) as exc:
            messagebox.showerror(tr("Macros y AFK"),tr(str(exc)),parent=self.root);return
        self.macro_config=settings;self.request_save();self.update_macro()

    def stop_macro(self):
        diag.record("Macro stop requested")
        self.macro_runner.stop();self.update_macro()

    def update_macro(self):
        state,value=self.macro_runner.status
        focused=not self.demo and self.root.focus_displayof() is not None if self.macro_runner.running else False
        if not self.demo and not focused:self.macro_guard.set()
        else:self.macro_guard.clear()
        if not self.demo and state=="running" and focused:
            # Returning to the control window stops outgoing input immediately.
            self.macro_runner.stop();state,value=self.macro_runner.status
        text=tr("Macro detenida")
        if state=="starting":text=tr("Iniciando macro…")
        elif state=="countdown":text=tr("Inicia en {n} s",n=value)
        elif state=="running":text=tr("Macro activa · {key}",key=value)
        elif state=="error":text=tr("Error de macro: ")+tr(value)
        if self.macro_status.get()!=text:self.macro_status.set(text)
        active=self.macro_runner.running
        if active!=self.macro_last_active:
            self.macro_start_button.config(state="disabled" if active else "normal");self.macro_last_active=active
        if active and not self.macro_stop_header.winfo_manager():self.macro_stop_header.pack(side="right",padx=5)
        elif not active and self.macro_stop_header.winfo_manager():self.macro_stop_header.pack_forget()

    def choose_game_style(self,*_):
        selected=self.game_list.curselection()
        if selected and self.game_style.get()!=GAME_STYLES[selected[0]]:self.game_style.set(GAME_STYLES[selected[0]])

    def sync_game_style(self):
        n=GAME_STYLES.index(self.game_style.get())
        if self.game_list.curselection()!=(n,):
            self.game_list.selection_clear(0,"end");self.game_list.selection_set(n);self.game_list.see(n)
        self.request_save()
        if self.mode.get()=="Gamer":self.configure_gamer_audio()

    def fnf_key_name(self,i):
        return fnf_key_name(i)

    def update_fnf_summary(self):
        self.fnf_summary.set("FNF: "+"  ·  ".join(self.fnf_key_name(i) for i in self.fnf_keys))

    def configure_fnf(self):
        dialog=tk.Toplevel(self.root);dialog.title(tr("Personalizar FNF"));dialog.configure(bg=BG)
        dialog.transient(self.root);dialog.resizable(False,False)
        wrap=tk.Frame(dialog,bg=CARD,padx=20,pady=16);wrap.pack(fill="both",expand=True,padx=12,pady=12)
        label(wrap,"Cuatro carriles FNF",14,bold=True,bg=CARD).pack(anchor="w",pady=(0,6))
        label(wrap,"Escribe una tecla por carril (ej. D, F, J, K). Para modificadores, usa Ctrl L/R, Shift L/R o Alt L/R.",9,MUTED,bg=CARD,
            wraplength=430,justify="left").pack(anchor="w")
        selectable=[i for i,k in enumerate(KEYS) if k[2]!="Fn"]
        keynames=[self.fnf_key_name(i) for i in selectable]
        assert len(set(keynames))==len(keynames)
        draft_keys=[tk.StringVar(dialog,value=self.fnf_key_name(i)) for i in self.fnf_keys]
        draft_colors=self.fnf_colors.copy();draft_idle=tk.IntVar(dialog,value=self.fnf_idle.get());draft_offset=tk.IntVar(dialog,value=self.fnf_offset.get())
        cells=tk.Frame(wrap,bg=CARD);cells.pack(fill="x",pady=8);swatches=[];entries=[]
        def repaint():
            for btn,c in zip(swatches,draft_colors):btn.config(bg=c,fg=contrast_text(c),activebackground=c,activeforeground=contrast_text(c))
        def pick(n):
            c=self.pick_color(draft_colors[n],parent=dialog)
            if c:draft_colors[n]=c;repaint()
        for n in range(4):
            label(cells,("←","↓","↑","→")[n],size=15,bold=True,bg=CARD).grid(row=n,column=0,padx=(0,10),pady=5)
            cb=ttk.Combobox(cells,textvariable=draft_keys[n],values=keynames,state="normal",width=16)
            cb.grid(row=n,column=1,sticky="ew",padx=4,pady=5);entries.append(cb)
            cb.bind("<FocusIn>",lambda e:e.widget.selection_range(0,"end"))
            sw=tk.Button(cells,text=tr("Color del carril"),relief="flat",width=19,command=lambda n=n:pick(n));sw.grid(row=n,column=2,sticky="ew",padx=4,pady=5);swatches.append(sw)
        cells.columnconfigure(1,weight=1);cells.columnconfigure(2,weight=1);repaint()
        slider(wrap,"Brillo en reposo FNF",draft_idle,0,100,fmt="{} %").pack(fill="x",pady=(2,6))
        slider(wrap,"Retardo RGB de audio FNF",draft_offset,0,250,fmt="{} ms").pack(fill="x")
        label(wrap,"En color automático se usa la paleta musical; los colores manuales se conservan.",9,MUTED,bg=CARD,wraplength=430,justify="left").pack(anchor="w")
        presets=tk.Frame(wrap,bg=CARD);presets.pack(fill="x",pady=(8,0))
        def preset(names):
            for var,name in zip(draft_keys,names):var.set(name)
        for names in (("D","F","J","K"),("A","S","K","L"),("Z","X","N","M"),("Z","X",",",".")):
            button(presets," ".join(names),lambda seq=names:preset(seq),size=9,padx=5).pack(side="left",padx=(0,4))
        def reset():
            preset(("D","F","J","K"));draft_colors[:]=FNF_COLORS;draft_idle.set(FNF_IDLE);draft_offset.set(0);repaint()
        button(presets,"Restablecer",reset,size=9).pack(side="right")
        footer=tk.Frame(wrap,bg=CARD);footer.pack(fill="x",pady=(14,0))
        def commit():
            keys=[]
            for n,v in enumerate(draft_keys):
                try:keys.append(resolve_fnf_key(v.get()))
                except ValueError:
                    messagebox.showerror(tr("Personalizar FNF"),tr("Tecla FNF inválida: {key}. Escribe una tecla física del TS61.",key=v.get()),parent=dialog)
                    entries[n].focus_set();entries[n].selection_range(0,"end");return
            if len(set(keys))!=4:
                messagebox.showerror(tr("Personalizar FNF"),tr("Elige cuatro teclas FNF distintas."),parent=dialog);return
            self.fnf_keys[:]=keys;self.fnf_colors[:]=draft_colors;self.fnf_idle.set(draft_idle.get());self.fnf_offset.set(draft_offset.get());self.audio_offset.reset();self.update_fnf_summary();self.request_save()
            if self.game_style.get() not in FNF_STYLES:self.game_style.set("FNF gamer")
            if self.game_engine:self.game_engine.events.clear()
            self.smoother.reset()
            dialog.destroy()
        button(footer,"Cancelar",dialog.destroy).pack(side="right",padx=(6,0))
        button(footer,"Guardar",commit,"accent").pack(side="right")
        dialog.grab_set();entries[0].focus_set()
        entries[0].selection_range(0,"end")

    def choose_game_color(self,n):
        c=self.pick_color(self.game_colors[n])
        if c:
            self.game_colors[n]=c;self.game_source.set("Manual");self.gamer_source_changed();self.paint_game_buttons()

    def paint_game_buttons(self):
        for b,c in zip(self.game_buttons,self.game_palette_preview or self.game_colors):
            fg=contrast_text(c);b.configure(bg=c,fg=fg,activebackground=c,activeforeground=fg)

    # ── Página: Efectos nativos ──
    def page_native(self,page):
        o,box,_=card(page,"Efectos integrados del teclado");o.pack(fill="both",expand=True)
        label(box,"Son efectos del propio teclado. Elegir uno sale del modo personalizado de la app.",9,MUTED,bg=CARD).pack(anchor="w",pady=(0,8))
        g=tk.Frame(box,bg=CARD);g.pack(fill="both",expand=True)
        for n in range(20):
            g.columnconfigure(n%5,weight=1,uniform="n");g.rowconfigure(n//5,weight=1)
            button(g,tr("Efecto {n}",n=f"{n+1:02d}"),lambda n=n+1:self.native_apply(n),size=11,pady=6).grid(row=n//5,column=n%5,sticky="nsew",padx=3,pady=3)

    # ── Página: Calibración ──
    def page_calib(self,page):
        page.columnconfigure(0,weight=3,uniform="k");page.columnconfigure(1,weight=2,uniform="k");page.rowconfigure(0,weight=1)
        o,box,_=card(page,"Calibrar orden físico");o.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        label(box,var=self.sel_text,size=11,bold=True,bg=CARD).pack(anchor="w")
        label(box,var=self.map_status,size=10,fg=MUTED,bg=CARD).pack(anchor="w")
        button(box,"Calibración guiada",self.guided_calibration,"accent").pack(anchor="w",pady=5)
        r=tk.Frame(box,bg=CARD);r.pack(fill="x",pady=(12,6))
        label(r,"Índice LED",9,MUTED,bg=CARD).pack(side="left")
        button(r,"◀",lambda:self.step_index(-1),size=9,padx=8,pady=4).pack(side="left",padx=(10,2))
        tk.Spinbox(r,from_=0,to=115,textvariable=self.raw,width=5,bg=CARD2,fg=FG,buttonbackground=CARD2,insertbackground=FG,relief="flat",
            highlightthickness=1,highlightbackground=LINE).pack(side="left",ipady=3)
        button(r,"▶",lambda:self.step_index(1),size=9,padx=8,pady=4).pack(side="left",padx=(2,12))
        button(r,"Probar índice",self.probe).pack(side="left",padx=3)
        button(r,"Asignar a tecla",self.assign,"accent").pack(side="left",padx=3)
        r=tk.Frame(box,bg=CARD);r.pack(fill="x",pady=6)
        button(r,"◀ Tecla anterior",lambda:self.step_key(-1),size=9).pack(side="left",padx=(0,4))
        button(r,"Tecla siguiente ▶",lambda:self.step_key(1),size=9).pack(side="left")
        button(r,"Restablecer mapa",self.resetmap,size=9).pack(side="right")
        label(box,"El mapa inicial es de referencia: confirma cada tecla con la prueba.",8,MUTED,bg=CARD).pack(anchor="w",pady=(6,0))
        o,box,_=card(page,"Cómo calibrar");o.grid(row=0,column=1,sticky="nsew",padx=(8,0))
        txt=("1. Marca una tecla en el teclado de arriba.\n2. Pulsa «Probar índice»: se enciende un LED tenue.\n"
             "3. Si no es la tecla correcta, cambia el índice con ◀ ▶ hasta acertar.\n4. Pulsa «Asignar a tecla» y repite con las demás.\n\n"
             "Los cambios se guardan solos en tu perfil.")
        label(box,txt,9,FG,bg=CARD,justify="left",wraplength=300).pack(anchor="w")

    # ───────────────────────────── navegación ─────────────────────────────
    def show_page(self,name):
        self.page=name
        for n,f in self.pages.items():f.pack_forget()
        if name=="Inicio":
            self.editor_surface.grid_remove();self.stage.grid_remove()
            self.home.grid(row=0,column=0,sticky="nsew")
            self.update_dashboard()
            self.root.focus_set()
        else:
            self.home.grid_remove();self.editor_surface.grid()
            self.pages[name].pack(fill="both",expand=True)
            self.stage.configure(height=self.page_heights[name])
            self.update_paint_layout()
        for n,(t,u) in self.nav.items():
            t.configure(fg=FG if n==name else MUTED,bg=mix(CARD2,ACCENT,.15) if n==name else PANEL);u.configure(bg=ACCENT if n==name else PANEL)
        self.refresh_idx();self.update_cursor()

    def toggle_paint_focus(self):
        self.paint_focus=not self.paint_focus;self.update_paint_layout()
        self.cv.focus_set()

    def update_paint_layout(self):
        if self.page=="Iluminación":
            # Full-size keyboard by default; extra tools remain one click away.
            if not self.focus_button.winfo_manager():self.focus_button.pack(side="right",padx=6)
            if not self.paint_bar.winfo_manager():self.paint_bar.pack(fill="x",pady=(0,4),before=self.cv)
            if not self.paint_quick.winfo_manager():self.paint_quick.pack(fill="x",pady=(6,0))
            if self.paint_focus:self.stage.grid_remove()
            else:self.stage.grid()
            self.focus_button.config(text=tr("Más herramientas" if self.paint_focus else "Pintar en grande"))
        else:
            self.focus_button.pack_forget();self.paint_bar.pack_forget();self.paint_quick.pack_forget();self.stage.grid()

    def pick_color(self,initial,parent=None):
        return choose_color(parent or self.root,initial,tr=tr,theme=dict(bg=BG,panel=CARD2,fg=FG,muted=MUTED,accent=ACCENT),family=DISPLAY_FAMILY)

    def update_focus_colors(self):
        for n,(b,var) in enumerate(zip(self.focus_swatches,(self.brush,self.brush2))):
            c=var.get();fg=contrast_text(c)
            b.config(text=f"{'AB'[n]}  {c.upper()}",bg=c,fg=fg,activebackground=c,activeforeground=fg)

    def update_cursor(self):
        tool="select" if self.page=="Calibración" else self.tool.get()
        try:self.cv.configure(cursor=self.CURSORS.get(tool,"arrow"))
        except tk.TclError:pass

    def set_connected(self,ok):
        self.protocol_ready=ok
        if not ok:self.firmware=hw.Report("unknown");self.firmware_text.set(tr(self.firmware.message))
        if ok:self.connected_at=time.monotonic()
        self.pill.set(tr("Modo demostración" if self.demo else "●  RFG61 conectado" if ok else "○  Sin conexión"))
        self.pill_lbl.configure(fg=OK if ok else MUTED)
        if hasattr(self,"home_connection"):self.home_connection.configure(fg=OK if ok else MUTED)
        self.update_presence()

    def show_help(self):
        messagebox.showinfo(tr("Atajos"),tr("B Pincel · E Borrador · I Cuentagotas · G Relleno · S Selección · D Degradado\n\n"
            "Clic derecho en una tecla: cuentagotas\nCtrl+Z / Ctrl+Y: deshacer / rehacer\nCtrl+A: seleccionar todo\n"
            "Ctrl+Enter: aplicar al teclado\nEsc: quitar selección múltiple\n\nCon la herramienta Degradado arrastra sobre el teclado "
            "para pintar de color A a color B en esa dirección."),parent=self.root)

    def bind_keys(self):
        r=self.root
        r.bind("<Control-z>",lambda e:self.undo());r.bind("<Control-y>",lambda e:self.redo())
        r.bind("<Control-a>",self.key_select_all);r.bind("<Control-Return>",lambda e:self.apply());r.bind("<Key>",self.on_key)

    def typing(self):
        try:return isinstance(self.root.focus_get(),(tk.Entry,tk.Spinbox,ttk.Combobox))
        except KeyError:return False

    def key_select_all(self,ev):
        if self.page in ("Inicio","Macros y AFK") or self.typing():return
        self.select_all();return "break"

    def on_key(self,ev):
        if ev.keysym.lower()=="escape" and self.macro_runner.running:self.stop_macro();return "break"
        if self.page in ("Inicio","Macros y AFK") or self.mode.get()=="Gamer" or self.typing() or ev.state&4:return
        k=ev.keysym.lower();tools={"b":"brush","e":"erase","i":"pick","g":"fill","s":"select","d":"gradient"}
        if k in tools:self.tool.set(tools[k])
        elif k=="escape":self.selected={self.focus};self.refresh()

    # ───────────────────────────── teclado (lienzo) ─────────────────────────────
    def layout_keys(self,*_):
        cv=self.cv;cv.delete("all")
        W=max(cv.winfo_width(),60);H=max(cv.winfo_height(),60)
        unit=max(10,min((W-42)/15,(H-34)/5));self.unit=unit
        x0=(W-unit*15)/2;y0=(H-unit*5)/2;pad=max(5,min(14,unit*.20,(H-unit*5)/2-2,(W-unit*15)/2-2))
        if IS_RETRO:
            cv.create_rectangle(x0-pad+3,y0-pad+3,x0+unit*15+pad+3,y0+unit*5+pad+3,fill="#647582",outline="")
            cv.create_rectangle(x0-pad,y0-pad,x0+unit*15+pad,y0+unit*5+pad,fill=BOARD_BG,outline=LINE,width=2)
        elif self.theme_name in ("Fury Strike","Fury Command"):
            l,t,r,b=x0-pad,y0-pad,x0+unit*15+pad,y0+unit*5+pad
            c=max(5,pad*.8)
            cv.create_polygon(l+c,t,r,t,r,b-c,r-c,b,l,b,l,t+c,fill=BOARD_BG,outline=LINE,width=2)
            cv.create_line(l+c,t,l+unit*3,t,fill=ACCENT,width=3)
            cv.create_line(r-unit*2,b,r-c,b,r,b-c,fill=ACCENT,width=3)
        else:
            cv.create_polygon(rrect(x0-pad,y0-pad,x0+unit*15+pad,y0+unit*5+pad,pad*1.3),smooth=True,fill=BOARD_BG,outline=LINE,width=1)
        self.rects=[];self.poly=[];self.txt=[];self.idx=[]
        gap=max(1.5,unit*.028);rad=max(3,unit*.12)
        for i,(r,c,k,w) in enumerate(KEYS):
            x=x0+unit*sum(t[1] for t in ROWS[r][:c]);y=y0+unit*r
            rc=(x+gap,y+gap,x+unit*w-gap,y+unit-gap);self.rects.append(rc)
            if IS_RETRO:self.poly.append(cv.create_rectangle(*rc,fill=CARD,outline=LINE,width=2))
            elif self.theme_name in ("Fury Strike","Fury Command"):
                l,t,rgt,b=rc;cut=min(5,rad)
                self.poly.append(cv.create_polygon(l+cut,t,rgt,t,rgt,b-cut,rgt-cut,b,l,b,l,t+cut,fill=CARD,outline=LINE,width=1))
            else:self.poly.append(cv.create_polygon(rrect(*rc,rad),smooth=True,fill=CARD,outline=LINE,width=1))
            fs=max(7,round(unit*(.2 if len(k)<=1 else .14)))
            self.txt.append(cv.create_text((rc[0]+rc[2])/2,(rc[1]+rc[3])/2-unit*.06,text=k,fill=FG,font=(DISPLAY_FAMILY,fs,"bold")))
            self.idx.append(cv.create_text((rc[0]+rc[2])/2,rc[3]-unit*.14,text="",fill=MUTED,font=(DISPLAY_FAMILY,max(6,round(unit*.13)))))
        self.refresh_idx();self.refresh()

    def key_at(self,x,y):
        for i,(a,b,c,d) in enumerate(self.rects):
            if a<=x<=c and b<=y<=d:return i
        return None

    def style_key(self,i):
        vals=self.live_preview or self.palette;b=self.brightness.get()/100
        s=tuple(round(x*b) for x in color(vals[i]))
        fill=hexcolor(tuple(min(255,round(24+x*.80)) for x in s))
        edge=mix(fill,"#ffffff",.18) if max(s)>40 else LINE;width=1
        if i in self.selected:edge="#75abff" if IS_LIGHT else ACCENT2;width=3
        elif i==self.hover:edge=contrast_text(fill);width=2
        fg=contrast_text(fill)
        cv=self.cv;cv.itemconfigure(self.poly[i],fill=fill,outline=edge,width=width)
        cv.itemconfigure(self.txt[i],fill=fg);cv.itemconfigure(self.idx[i],fill=mix(fg,fill,.4),text=str(self.mapping[i]))

    def refresh(self):
        if not self.poly:return
        for i in range(61):self.style_key(i)
        k=KEYS[self.focus];self.sel_text.set(tr("{key}  ·  índice {index}  ·  {count} seleccionada(s)",key=k[2],index=self.mapping[self.focus],count=len(self.selected)))

    def refresh_idx(self):
        if not self.idx:return
        state="normal" if (self.show_idx.get() or self.page=="Calibración") else "hidden"
        for t in self.idx:self.cv.itemconfigure(t,state=state)

    def set_focus(self,i):
        self.focus=i;self.raw.set(self.mapping[i])

    # ── ratón ──
    def on_press(self,ev):
        self.cv.focus_set()
        i=self.key_at(ev.x,ev.y);add=bool(ev.state&0x0005)
        if self.mode.get()=="Gamer":
            if self.demo and i is not None and self.game_engine:self.game_engine.press(i);self.sound_press()
            return
        tool="select" if (self.page=="Calibración" or self.mode.get()=="Música") else self.tool.get()
        if i is not None:self.set_focus(i)
        self.drag=None;self.drag_seen=set();self.last_drag_xy=(ev.x,ev.y)
        if tool in ("brush","erase"):
            self.checkpoint();self.drag="paint"
            if tool=="brush":self.remember(self.brush.get())
            self.paint_key(i)
        elif tool=="pick":
            if i is not None:self.set_brush(self.palette[i])
        elif tool=="fill":
            self.checkpoint();self.fill_at(i);self.changed()
        elif tool=="gradient":self.drag=("grad",ev.x,ev.y)
        else:
            base=set(self.selected) if add else set();self.drag=("select",ev.x,ev.y,base)
            if i is not None:self.selected=(base^{i}) if add else {i}
            elif not add:self.selected=set()
            self.refresh()

    def on_drag(self,ev):
        d=self.drag
        if d is None:return
        if d=="paint":
            end=(ev.x,ev.y)
            for x,y in stroke_points(self.last_drag_xy or end,end,self.unit*.18):
                self.paint_key(self.key_at(x,y))
            self.last_drag_xy=end
            return
        self.cv.delete("ov")
        if d[0]=="grad":
            self.cv.create_line(d[1],d[2],ev.x,ev.y,fill=ACCENT2,width=3,arrow="last",tags="ov")
        else:
            x0,y0=d[1],d[2];self.cv.create_rectangle(x0,y0,ev.x,ev.y,outline=ACCENT2,dash=(4,3),tags="ov")
            if abs(ev.x-x0)>4 or abs(ev.y-y0)>4:
                lx,hx=sorted((x0,ev.x));ly,hy=sorted((y0,ev.y))
                hit={i for i,(a,b,c,e) in enumerate(self.rects) if a<=hx and c>=lx and b<=hy and e>=ly}
                new=d[3]|hit
                if new!=self.selected:self.selected=new;self.refresh()

    def on_release(self,ev):
        d=self.drag
        if d=="paint":self.on_drag(ev)
        self.drag=None;self.last_drag_xy=None;self.cv.delete("ov")
        if d=="paint":
            if self.undo_stack and self.undo_stack[-1]==self.palette:self.undo_stack.pop()
            self.changed()
        elif d and d[0]=="grad":self.drag_gradient(d[1],d[2],ev.x,ev.y)

    def on_pick(self,ev):
        i=self.key_at(ev.x,ev.y)
        if i is not None:self.set_brush(self.palette[i])

    def on_motion(self,ev):
        i=self.key_at(ev.x,ev.y)
        if i!=self.hover:
            old,self.hover=self.hover,i
            for j in (old,i):
                if j is not None:self.style_key(j)

    def on_leave(self,ev):
        old,self.hover=self.hover,None
        if old is not None:self.style_key(old)

    # ───────────────────────────── pintura ─────────────────────────────
    def checkpoint(self):
        self.undo_stack.append(self.palette.copy());self.redo_stack.clear()
        if len(self.undo_stack)>100:self.undo_stack.pop(0)

    def undo(self):
        if self.undo_stack:self.redo_stack.append(self.palette.copy());self.palette[:]=self.undo_stack.pop();self.changed()

    def redo(self):
        if self.redo_stack:self.undo_stack.append(self.palette.copy());self.palette[:]=self.redo_stack.pop();self.changed()

    def changed(self):
        self.refresh();self.request_save();self.request_live()
        if self.page=="Inicio":self.update_dashboard()

    def request_live(self,delay=60):
        """Envía al teclado mientras pintas (como máximo una vez cada `delay` ms)."""
        if self.firmware.custom and not self.calibrating and self.mode.get()=="Editor" and self.live.get() and self.live_job is None:
            self.live_job=self.root.after(delay,self.apply_live)

    def apply_live(self):
        self.live_job=None
        if self.mode.get()=="Editor" and self.live.get():self.apply(quiet=True)

    def paint_key(self,i):
        if i is None or i in self.drag_seen:return
        self.drag_seen.add(i);new="#000000" if self.tool.get()=="erase" else self.brush.get()
        if self.palette[i]!=new:
            self.palette[i]=new;self.style_key(i);self.request_live()

    def fill_at(self,i):
        if i is None:return
        if len(self.selected)>1 and i in self.selected:targets=self.selected
        else:targets=[j for j in range(61) if self.palette[j]==self.palette[i]]
        for j in targets:self.palette[j]=self.brush.get()

    def targets(self):
        return sorted(self.selected) if len(self.selected)>1 else list(range(61))

    def set_colors(self,fn):
        self.checkpoint()
        for i in self.targets():self.palette[i]=fn(i)
        self.changed()

    def paint_selection(self):
        self.checkpoint()
        for i in self.selected:self.palette[i]=self.brush.get()
        self.changed()

    def do_gradient(self):
        stops=GRADIENTS.get(self.grad_name.get()) or [self.brush.get(),self.brush2.get()];dirn=self.grad_dir.get()
        def t(i):
            x,y,d=GEO[i][2],GEO[i][3],GEO[i][5]
            return {"Horizontal":x,"Vertical":y,"Diagonal":(x+y*.6)/1.6,"Radial":min(1,d)}[dirn]
        self.set_colors(lambda i:gradient_at(stops,t(i)))

    def drag_gradient(self,x0,y0,x1,y1):
        dx,dy=x1-x0,y1-y0;L=dx*dx+dy*dy
        if L<64:return
        a,b=self.brush.get(),self.brush2.get()
        def f(i):
            rc=self.rects[i];cx=(rc[0]+rc[2])/2;cy=(rc[1]+rc[3])/2
            return mix(a,b,cl(((cx-x0)*dx+(cy-y0)*dy)/L))
        self.set_colors(f)

    def preset(self,kind):
        a,b=self.brush.get(),self.brush2.get()
        fns={"chess":lambda i:a if (KEYS[i][0]+KEYS[i][1])%2==0 else b,"solid":lambda i:a,
             "random":lambda i:hexcolor(hsv(random.random())),"off":lambda i:"#000000"}
        self.set_colors(fns[kind])

    # ── color del pincel ──
    def hsv_of(self,c):
        h,s,v=colorsys.rgb_to_hsv(*(x/255 for x in color(c)));return (round(h*360),round(s*100),round(v*100))

    def set_brush(self,c):
        self.brush.set(c);self.sw.configure(bg=c);self.hexvar.set(c);self.update_focus_colors()
        self._lock=True
        try:self.H.set(self.hsv_of(c)[0]);self.S.set(self.hsv_of(c)[1]);self.V.set(self.hsv_of(c)[2])
        finally:self._lock=False

    def set_brush2(self,c):
        self.brush2.set(c);self.sw2.configure(bg=c);self.update_focus_colors()

    def on_hsv(self):
        new=(self.H.get(),self.S.get(),self.V.get())
        if self._lock or new==self.hsv_of(self.brush.get()):return
        c=hexcolor(hsv(new[0]/360,new[1]/100,new[2]/100));self.brush.set(c);self.sw.configure(bg=c);self.hexvar.set(c);self.update_focus_colors()

    def hex_entered(self,*_):
        s=self.hexvar.get().strip().lower()
        if not s.startswith("#"):s="#"+s
        try:color(s);self.set_brush(s)
        except ValueError:self.hexvar.set(self.brush.get())

    def choose_brush(self):
        c=self.pick_color(self.brush.get())
        if c:self.set_brush(c);self.remember(c)

    def choose_brush2(self):
        c=self.pick_color(self.brush2.get())
        if c:self.set_brush2(c)

    def remember(self,c):
        if c in self.recent:self.recent.remove(c)
        self.recent.insert(0,c);del self.recent[10:]
        for n,f in enumerate(self.recent_sw):f.configure(bg=self.recent[n] if n<len(self.recent) else CARD2)

    def use_recent(self,n,second=False):
        if n<len(self.recent):(self.set_brush2 if second else self.set_brush)(self.recent[n])

    # ── selección ──
    def select_all(self):self.selected=set(range(61));self.refresh()
    def clear_sel(self):self.selected=set();self.refresh()
    def invert_sel(self):self.selected=set(range(61))-self.selected;self.refresh()
    def sel_where(self,pred):
        s={i for i,(r,c,k,w) in enumerate(KEYS) if pred(i,r,c,k)}
        if s:self.selected=s;self.refresh()
    def sel_row(self):
        r0=KEYS[self.focus][0];self.sel_where(lambda i,r,c,k:r==r0)
    def sel_col(self):
        x0=GEO[self.focus][2];self.sel_where(lambda i,r,c,k:abs(GEO[i][2]-x0)<.05)

    # ───────────────────────────── calibración ─────────────────────────────
    def read_index(self):
        try:n=int(self.raw.get());assert 0<=n<SLOTS;return n
        except (ValueError,AssertionError,tk.TclError):self.set_status("Índice entre 0 y 115");return None

    def assign(self):
        n=self.read_index()
        if n is None:return
        old=self.mapping[self.focus]
        if n in self.mapping:self.mapping[self.mapping.index(n)]=old
        self.mapping[self.focus]=n;self.update_map_status();self.refresh();self.request_save();self.set_status("Índice asignado")

    def probe(self):
        if not self.custom_ready():return
        n=self.read_index()
        if n is None:return
        self.stop_audio(False);self.last_sent=None
        frame=bytearray(SLOTS*3);frame[n*3:n*3+3]=bytes([32,32,32]);frame=bytes(frame)
        self.submit(lambda:self.worker_frame(frame,None,None),tr("Probando índice {n}…",n=n))

    def step_index(self,d):
        n=self.read_index()
        if n is None:return
        self.raw.set((n+d)%SLOTS);self.probe()

    def step_key(self,d):
        i=(self.focus+d)%61;self.selected={i};self.set_focus(i);self.refresh()

    def resetmap(self):
        self.mapping[:]=DEFAULT_MAP;self.calibrated_map=None;self.update_map_status();self.raw.set(self.mapping[self.focus]);self.refresh();self.request_save();self.set_status("Mapa de referencia restaurado")

    # ───────────────────────────── hardware ─────────────────────────────
    def custom_ready(self,quiet=False):
        if self.calibrating:return False
        if self.firmware.custom:return True
        if not quiet:self.set_status(self.firmware.message)
        return False

    def update_map_status(self):
        self.map_status.set(tr("61 LEDs confirmados" if self.calibrated_map==self.mapping else "Mapa sin calibrar"))

    def hardware_permissions(self):
        options={k:startup_setup.option(CONFIG,k) for k in ("gamer_allowed","calibration_pending")}
        startup_setup.permissions_dialog(self.root,CONFIG,options)
        for k,v in options.items():startup_setup.set_option(CONFIG,k,v)
        if not options["gamer_allowed"]:
            self.stop_key_sounds()
            if self.mode.get()=="Gamer":self.stop_audio(False)
        if options["calibration_pending"] and self.firmware.custom:
            startup_setup.set_option(CONFIG,"calibration_pending",False);self.guided_calibration()

    def guided_calibration(self):
        if not self.custom_ready():return
        if self.future is not None:
            self.set_status("Ocupado; espera un momento y vuelve a intentar.");return
        self.stop_audio(False);self.pending=False;self.calibrating=True
        if self.live_job is not None:self.root.after_cancel(self.live_job);self.live_job=None
        self.show_page("Calibración")
        guide=hw.Calibration(self.mapping)
        win=tk.Toplevel(self.root);win.title(tr("Calibración guiada"));win.geometry("540x330");win.configure(bg=BG);win.transient(self.root);win.grab_set()
        box=tk.Frame(win,bg=BG,padx=20,pady=15);box.pack(fill="both",expand=True)
        caption=tk.StringVar();candidate=tk.StringVar(value=str(guide.candidate));note=tk.StringVar()
        label(box,var=caption,size=16,bold=True,bg=BG).pack(anchor="w")
        label(box,"Prueba el índice. Confirma únicamente si se ilumina la tecla indicada.",10,MUTED,bg=BG,wraplength=490,justify="left").pack(anchor="w",pady=12)
        row=tk.Frame(box,bg=BG);row.pack(fill="x")
        tk.Spinbox(row,from_=0,to=115,textvariable=candidate,width=6).pack(side="left",padx=5)
        def current():
            try:
                n=int(candidate.get())
                if 0<=n<116:return n
            except ValueError:pass
            return None
        def test():
            n=current()
            if n is None or n in guide.mapping[:guide.index] or self.future is not None:return
            self.calibration_ack=None
            frame=bytearray(348);frame[n*3:n*3+3]=b"\x20\x20\x20"
            def work():
                self.link.run(lambda k:k.send_frame(bytes(frame),None))
                return ("calibration",n)
            self.submit(work,"Probando índice…")
        test_btn=button(row,"Probar índice",test);test_btn.pack(side="left",padx=6)
        def close(commit=False):
            if self.future is not None:return
            self.calibrating=False;self.calibration_ack=None;self.last_sent=None
            if commit:
                self.mapping[:]=guide.mapping;self.calibrated_map=self.mapping.copy();self.raw.set(self.mapping[self.focus]);self.update_map_status();self.save();self.refresh()
            win.destroy()
            if self.firmware.custom:self.apply(quiet=True)
        def confirm():
            n=current()
            if n is None or self.calibration_ack!=n or self.future is not None or not self.firmware.custom:return
            try:guide.confirm(n)
            except ValueError:return
            self.calibration_ack=None
            if guide.done:close(True);return
            candidate.set(str(guide.candidate))
        confirm_btn=button(box,"Confirmar y siguiente",confirm,"accent")
        confirm_btn.pack(fill="x",pady=(15,3))
        label(box,var=note,size=10,fg=MUTED,bg=BG,wraplength=490,justify="left").pack(anchor="w")
        button(box,"Cancelar",close).pack(side="bottom",anchor="e")
        win.protocol("WM_DELETE_WINDOW",close)
        self.calibration_ack=None
        def poll():
            if not win.winfo_exists():return
            caption.set(f"{guide.index+1}/61  ·  {fnf_key_name(guide.index)}")
            n=current();valid=n is not None and n not in guide.mapping[:guide.index] and self.firmware.custom
            ready=valid and self.future is None
            test_btn.config(state="normal" if ready else "disabled")
            confirm_btn.config(state="normal" if ready and self.calibration_ack==n else "disabled")
            note.set(tr("LED confirmado por HID; verifica la tecla físicamente." if ready and self.calibration_ack==n else "Prueba un LED sin confirmar." if valid else "LED inválido, ya confirmado o teclado desconectado."))
            win.after(100,poll)
        poll()

    def set_status(self,message):
        self.status.set(tr_error(message))

    def submit(self,job,msg="Enviando…",quiet=False):
        if getattr(self,"closing",False):return False
        if self.future is not None:
            if not quiet:self.set_status("Ocupado; espera un momento y vuelve a intentar.")
            return False
        if not quiet:self.set_status(msg);diag.record("Hardware task queued")
        self.future=self.executor.submit(job);return True

    def worker_frame(self,frame,previous,epoch):
        self.link.run(lambda k:k.send_frame(frame,previous))
        return ("sent",frame,epoch)

    def apply(self,quiet=False):
        if not self.custom_ready(quiet):return
        if self.mode.get()!="Editor":self.stop_audio(False)
        frame=frame_for(self.mapping,self.palette,self.brightness.get());prev=self.last_sent
        if not self.submit(lambda:self.worker_frame(frame,prev,None),"Enviando iluminación…",quiet):self.pending=True
        if not quiet:self.save()

    def connect(self):
        if self.mode.get()!="Editor":self.stop_audio(False)
        self.last_sent=None;self.pending=False
        if self.live_job is not None:self.root.after_cancel(self.live_job);self.live_job=None
        def work():
            self.link.close()
            try:return ("firmware",self.link.run(lambda k:k.probe_firmware()))
            except PermissionError:return ("firmware",hw.Report("permission"))
            except Exception:return ("firmware",hw.Report("absent" if self.presence.value is False else "unknown"))
        self.submit(work,"Buscando teclado…")

    def original(self):
        if not self.firmware.native:self.set_status(self.firmware.message);return
        self.stop_audio(False);self.last_sent=None;self.pending=False
        if self.live_job is not None:self.root.after_cancel(self.live_job);self.live_job=None
        def work():
            self.link.run(lambda k:k.restore_native());return "Modo nativo restaurado"
        if not self.submit(work):self.native_pending=work

    def native_apply(self,n):
        if not self.firmware.native:self.set_status(self.firmware.message);return
        self.stop_audio(False);self.last_sent=None;self.pending=False
        if self.live_job is not None:self.root.after_cancel(self.live_job);self.live_job=None
        def work():
            self.link.run(lambda k:k.native_effect(n));return tr("Efecto nativo {n:02d}",n=n)
        if not self.submit(work):self.native_pending=work

    def poll_future(self):
        f=self.future
        if f is None or not f.done():return
        self.future=None
        try:msg=f.result()
        except Exception as e:
            self.last_sent=None;self.set_connected(False)
            if self.mode.get()!="Editor":
                if self.mode.get()=="Música" and (self.presence.value is False):
                    self.resume_profile=self.profile();self.reconnect_pending=True
                self.stop_audio(False)
            diag.record("Hardware operation failed · "+type(e).__name__);self.set_status("Error: "+str(e));return
        if isinstance(msg,tuple) and msg[0]=="firmware":
            report=msg[1];self.set_connected(report.native);self.firmware=report
            self.firmware_text.set(tr(report.message));self.set_status(report.message)
            if report.mode == "native" and startup_setup.fury_assistent is not None and not self.demo:
                self.root.after_idle(lambda: startup_setup.fury_assistent.offer(self.root,i18n.LANG,self.firmware,demo=self.demo))
            if report.custom:
                if startup_setup.option(CONFIG,"calibration_pending") and not self.demo:
                    startup_setup.set_option(CONFIG,"calibration_pending",False);self.resume_profile=None
                    self.root.after_idle(self.guided_calibration)
                elif self.resume_profile is not None:self.root.after_idle(self.resume_music)
            return
        self.set_connected(True)
        if isinstance(msg,tuple) and msg[0]=="calibration":
            self.calibration_ack=msg[1];return
        if isinstance(msg,tuple):
            _,frame,epoch=msg
            if epoch is None:self.last_sent=frame;self.set_status("Iluminación aplicada")
            elif epoch==self.audio_epoch:self.last_sent=frame;self.audio_count+=1
        else:self.set_status(msg)

    # ───────────────────────────── música ─────────────────────────────
    def start_audio(self):
        if not self.custom_ready():return
        diag.record("Music visualizer start")
        self.stop_audio(False)
        self.pending=False
        if self.live_job is not None:self.root.after_cancel(self.live_job);self.live_job=None
        try:
            self.audio=None if self.demo else AudioMonitor()
            src=self.audio.start() if self.audio else "Simulación"
        except Exception as e:
            self.audio=None;self.set_status(str(e));return
        now=time.monotonic();self.next_frame=0.0;self.audio_count=0;self.audio_started=now;self.next_cycle=now+self.cycle_secs.get()
        self.song=SongPalette(artwork_enabled=self.media_read.get() and self.media_art.get());self.song.configure(self.audio_source.get())
        self.mode.set("Música");self.set_status("Audio: "+tr(src))

    def stop_audio(self,restore=False):
        self.audio_epoch+=1;self.last_sent=None
        if self.audio:self.audio.stop();self.audio=None
        if self.game_input:self.game_input.stop();self.game_input=None
        self.game_engine=None;self.song.stop()
        self.game_audio_attempted=False;self.game_audio_note="";self.game_palette_preview=None
        self.game_source_label.set("");self.paint_game_buttons()
        self.song_colors_preview=None;self.song_source_label.set("");self.paint_audio_buttons()
        self.mode.set("Editor");self.live_preview=None;self.sent_fps=None;self.smoother.reset()
        if restore:self.apply()
        self.refresh()

    def audio_frame(self,levels):
        levels=tuple(min(1,v*self.sens.get()/100) for v in levels)
        self.song.configure(self.audio_source.get())
        self.song_colors_preview=self.song.colors(getattr(self.audio,"color_levels",levels),self.audio_colors)
        return audio_palette(levels,self.style_name.get(),self.song_colors_preview,time.monotonic()*self.speed.get()/100,self.audio_source.get()!="Manual")

    def audio_step(self,now):
        if now-self.audio_started>=1:
            self.sent_fps=self.audio_count/(now-self.audio_started)
            self.set_status(tr("Música activa · {real:.0f}/{target} FPS enviados",real=self.sent_fps,target=self.fps.get()))
            self.audio_count=0;self.audio_started=now
        if self.auto_cycle.get() and now>=self.next_cycle:
            names=list(STYLES);self.set_style(names[(names.index(self.style_name.get())+1)%len(names)]);self.next_cycle=now+max(5,self.cycle_secs.get())
        if now>=self.next_frame and self.future is None:
            self.next_frame=now+1/int(self.fps.get())
            if self.audio and self.audio.error:
                err=self.audio.error;self.stop_audio(False);self.set_status(err);return
            levels=self.audio.levels if self.audio else tuple((math.sin(now*(2+i))+1)/2 for i in range(3))
            self.live_preview=self.smoother.apply(self.audio_frame(levels),self.music_smooth.get(),now)
            f=frame_for(self.mapping,self.live_preview,self.brightness.get())
            if f!=self.last_sent:
                self.submit(lambda f=f,p=self.last_sent,e=self.audio_epoch:self.worker_frame(f,p,e),quiet=True)
        if now>=self.next_preview:
            self.next_preview=now+1/10;self.refresh()
            self.paint_audio_buttons()
            self.song_source_label.set(tr("Paleta activa: ")+tr(self.song.origin))

    def music_source_changed(self,*_):
        self.request_save()
        if self.mode.get()=="Música":self.song.configure(self.audio_source.get())
        else:self.song_source_label.set("");self.song_colors_preview=None;self.paint_audio_buttons()

    def start_gamer(self):
        if not self.custom_ready():return
        if not self.demo and not startup_setup.option(CONFIG,"gamer_allowed"):
            if not messagebox.askyesno(tr("Permisos de hardware"),tr("Gamer necesita leer las pulsaciones del TS61. No se guardan. ¿Permitir?"),parent=self.root):return
            startup_setup.set_option(CONFIG,"gamer_allowed",True)
        diag.record("Gamer start (key values excluded)")
        self.sound_session.suspend_reader()
        self.stop_audio(False);self.pending=False;self.drag=None;self.drag_seen=set()
        if self.live_job is not None:self.root.after_cancel(self.live_job);self.live_job=None
        try:
            self.game_input=None if self.demo else new_input()
            if self.game_input:self.game_input.start()
        except Exception as e:
            if self.game_input:self.game_input.stop()
            self.game_input=None;self.set_status(str(e));return
        self.game_engine=Reactive(GEO,[k[2] for k in KEYS])
        now=time.monotonic();self.next_frame=0.0;self.next_preview=0.0;self.audio_count=0;self.audio_started=now
        self.audio_offset.reset();self.song=SongPalette(artwork_enabled=self.media_read.get() and self.media_art.get());self.mode.set("Gamer");self.configure_gamer_audio();self.set_status("Gamer activo")

    def gamer_source_changed(self,*_):
        self.request_save();self.game_palette_preview=None
        if self.mode.get()=="Gamer":
            self.game_audio_attempted=False
            self.configure_gamer_audio()
        else:self.game_source_label.set("")
        self.paint_game_buttons()

    def configure_gamer_audio(self):
        """Capture default output only if the selected mode needs it.
        Losing audio must never disable key-triggered effects.
        """
        source=self.game_source.get();self.song.configure(source)
        want=(source!="Manual" or self.game_style.get()=="FNF musical")
        if not want:
            if self.audio:self.audio.stop();self.audio=None
            self.game_audio_attempted=False;self.game_audio_note=""
        elif not self.demo and self.audio is None and not self.game_audio_attempted:
            self.game_audio_attempted=True;monitor=None
            try:
                monitor=AudioMonitor();monitor.start();self.audio=monitor;self.game_audio_note=""
            except Exception:
                if monitor:
                    try:monitor.stop()
                    except Exception:pass
                self.audio=None;self.game_audio_note=tr("Audio no disponible; reacción a teclas activa.")

    def gamer_levels(self,now):
        if self.audio:
            if self.audio.error:
                try:self.audio.stop()
                except Exception:pass
                self.audio=None;self.game_audio_note=tr("Audio no disponible; reacción a teclas activa.")
            else:return self.audio.levels
        if self.demo and (self.game_source.get()!="Manual" or self.game_style.get()=="FNF musical"):
            return tuple((math.sin(now*(2+i))+1)/2 for i in range(3))
        return (0,0,0)

    def gamer_step(self,now):
        if self.game_engine is None:return
        if self.game_input:
            for index,t in self.game_input.drain():
                self.game_engine.press(index,t)
                self.sound_press()
            if self.game_input.error:
                err=self.game_input.error;self.stop_key_sounds();self.stop_audio(False);self.set_status(err);return
            now=time.monotonic()
        if now-self.audio_started>=1:
            self.sent_fps=self.audio_count/(now-self.audio_started)
            self.set_status(tr("Gamer activo · {real:.0f}/{target} FPS enviados",real=self.sent_fps,target=self.fps.get()))
            self.audio_count=0;self.audio_started=now
        if now>=self.next_frame and self.future is None:
            self.next_frame=now+1/int(self.fps.get())
            levels=self.gamer_levels(now)
            if self.game_style.get() in FNF_STYLES:levels=self.audio_offset.apply(levels,now,self.fnf_offset.get())
            source=self.game_source.get()
            automatic=source!="Manual"
            manual=self.fnf_colors if self.game_style.get() in FNF_STYLES else self.game_colors*2
            palette=self.song.colors(getattr(self.audio,"color_levels",levels),manual) if automatic else None
            self.game_palette_preview=palette
            self.live_preview=self.game_engine.render(now,self.game_style.get(),*self.game_colors,self.game_duration.get()/1000,self.palette,self.game_ambient.get(),
                fnf_keys=self.fnf_keys,fnf_colors=self.fnf_colors,fnf_idle=self.fnf_idle.get(),auto_palette=palette,levels=levels)
            self.live_preview=self.smoother.apply(self.live_preview,self.game_smooth.get(),now,immediate_attack=True)
            f=frame_for(self.mapping,self.live_preview,self.brightness.get())
            if f!=self.last_sent:self.submit(lambda f=f,p=self.last_sent,e=self.audio_epoch:self.worker_frame(f,p,e),quiet=True)
        if now>=self.next_preview:
            self.next_preview=now+.1;self.refresh();self.paint_game_buttons()
            self.game_source_label.set(tr("Paleta activa: ")+tr(self.song.origin)+("\n"+self.game_audio_note if self.game_audio_note else ""))

    def media_preferences(self,save=True):
        self.media.stop()
        allowed=self.media_read.get() and self.media_art.get()
        self.media=NowPlaying(artwork_enabled=allowed)
        self.song.set_artwork(allowed)
        self.media_cover_data=None;self.media_cover_photo=None
        self.media_art_label.config(image="",text="♫")
        if self.media_read.get() and not self.demo:self.media.start()
        self.update_media()
        if save:self.request_save()

    def copy_compatibility(self):
        mode=self.firmware.mode
        future=concurrent.futures.ThreadPoolExecutor(max_workers=1)
        task=future.submit(review.compatibility_report,mode)
        def finish():
            if not task.done():self.root.after(70,finish);return
            try:
                self.root.clipboard_clear();self.root.clipboard_append(task.result());self.set_status("Informe copiado")
            finally:future.shutdown(wait=False)
        finish()

    def sound_settings(self):
        existing=getattr(self,"sound_dialog",None)
        if existing is not None and existing.winfo_exists():existing.lift();return
        win=self.sound_dialog=tk.Toplevel(self.root)
        win.title(tr("Sonidos del teclado"));win.configure(bg=BG);win.transient(self.root);win.resizable(False,False)
        box=tk.Frame(win,bg=CARD,padx=20,pady=18);box.pack(fill="both",expand=True,padx=12,pady=12)
        label(box,"Sonidos del teclado",17,FG,True,bg=CARD).pack(anchor="w")
        label(box,"Una pulsación, un sonido. No se guardan teclas ni archivos.",10,MUTED,bg=CARD,wraplength=465,justify="left").pack(anchor="w",pady=(4,12))
        keys=list(key_sounds.PRESETS)
        if self.sound_choice.get()==key_sounds.CUSTOM:keys.append(key_sounds.CUSTOM)
        self.sound_selector=ttk.Combobox(box,state="readonly",values=[tr(k) for k in keys],width=36)
        self.sound_selector.set(tr(self.sound_choice.get()));self.sound_selector.pack(fill="x")
        self.sound_selector.bind("<<ComboboxSelected>>",lambda event:self.select_key_sound(self.sound_selector.get()))
        row=tk.Frame(box,bg=CARD);row.pack(fill="x",pady=(8,5))
        button(row,"Importar audio…",self.import_key_sound).pack(side="left",expand=True,fill="x",padx=(0,4))
        button(row,"Probar sonido",self.preview_key_sound).pack(side="left",expand=True,fill="x",padx=(4,0))
        slider(box,"Volumen",self.sound_volume,0,100,self.change_sound_volume,"{} %").pack(fill="x",pady=(6,4))
        label(box,"WAV · MP3 · OGG · FLAC · AIFF · OPUS · M4A · AAC · WMA",9,MUTED,bg=CARD,wraplength=465).pack(anchor="w",pady=(6,2))
        label(box,"Máximo 3 segundos por sonido. Algunos formatos requieren FFmpeg.",9,MUTED,bg=CARD,wraplength=465).pack(anchor="w",pady=(0,8))
        label(box,var=self.sound_state,size=11,fg=ACCENT2,bold=True,bg=CARD,wraplength=465,justify="left").pack(anchor="w",pady=(5,9))
        buttons=tk.Frame(box,bg=CARD);buttons.pack(fill="x")
        button(buttons,"Activar sonidos",self.start_key_sounds,"accent").pack(side="left",expand=True,fill="x",padx=(0,4))
        button(buttons,"Detener sonidos",self.stop_key_sounds).pack(side="left",expand=True,fill="x",padx=(4,4))
        button(buttons,"Cerrar",win.destroy).pack(side="right",padx=(4,0))
        label(box,"Solo durante esta sesión de UNO. No requiere firmware personalizado.",9,MUTED,bg=CARD,wraplength=465,justify="left").pack(anchor="w",pady=(9,0))

    def sound_message(self,key):
        self.sound_state.set(tr_error(key))

    def select_key_sound(self,value):
        name=next((k for k in key_sounds.PRESETS if tr(k)==value),None)
        if name is None:return
        if self.sound_loading:
            self.sound_selector.set(tr(self.sound_choice.get()));return
        try:
            self.sound_session.player.set_pcm(key_sounds.synthesize(name))
            self.sound_choice.set(name)
            # Imported sound is replaced and released, not kept in a history.
            self.sound_selector.configure(values=[tr(k) for k in key_sounds.PRESETS])
            self.sound_message("Sonidos activados" if self.sound_session.active else "Sonidos desactivados")
        except Exception:self.sound_message("Salida de audio no disponible.")

    def import_key_sound(self):
        if self.sound_loading:return
        patterns=" ".join("*"+ext for ext in key_sounds.FORMATS)
        path=filedialog.askopenfilename(parent=getattr(self,"sound_dialog",self.root),filetypes=[(tr("Archivos de audio"),patterns)])
        if not path:return
        self.sound_loading=True;self.sound_message("Decodificando audio…")
        result=queue.Queue(maxsize=1)
        def work():
            try:result.put((True,key_sounds.decode_local(path)))
            except key_sounds.SoundError as exc:result.put((False,str(exc)))
            except Exception:result.put((False,"No se pudo decodificar el audio."))
        threading.Thread(target=work,daemon=True,name="UNO sound import").start()
        def finish():
            if getattr(self,"closing",False):return
            try:ok,value=result.get_nowait()
            except queue.Empty:self.root.after(75,finish);return
            self.sound_loading=False
            if not ok:self.sound_message(value);return
            try:
                self.sound_session.player.set_pcm(value);self.sound_choice.set(key_sounds.CUSTOM)
                dialog=getattr(self,"sound_dialog",None)
                if dialog is not None and dialog.winfo_exists():
                    self.sound_selector.configure(values=[tr(k) for k in (*key_sounds.PRESETS,key_sounds.CUSTOM)])
                    self.sound_selector.set(tr(key_sounds.CUSTOM))
                self.sound_message("Audio importado en memoria.")
            except Exception:self.sound_message("Salida de audio no disponible.")
        finish()

    def change_sound_volume(self):
        self.sound_session.player.set_volume(int(self.sound_volume.get()))

    def preview_key_sound(self):
        try:self.change_sound_volume();self.sound_session.player.trigger()
        except key_sounds.SoundError as exc:self.sound_message(str(exc))
        except Exception:self.sound_message("Salida de audio no disponible.")

    def start_key_sounds(self):
        if self.sound_session.active or self.sound_loading:return
        if not self.demo:
            if not messagebox.askyesno(tr("Sonidos del teclado"),tr("Permitir leer exclusivamente las pulsaciones del TS61 mientras los sonidos estén activados. No se registra texto. ¿Continuar?"),parent=getattr(self,"sound_dialog",self.root)):return
        try:
            self.change_sound_volume()
            self.sound_session.start(shared=self.game_input is not None,demo=self.demo)
            self.sound_message("Sonidos activados")
        except Exception as exc:
            self.stop_key_sounds()
            self.sound_message(str(exc) if isinstance(exc,(key_sounds.SoundError,RuntimeError)) else "Salida de audio no disponible.")

    def stop_key_sounds(self):
        try:self.sound_session.stop()
        except Exception:pass
        self.sound_message("Sonidos desactivados")

    def sound_press(self):
        try:self.sound_session.on_shared_press()
        except Exception:self.stop_key_sounds();self.sound_message("Salida de audio no disponible.")

    def poll_key_sounds(self):
        if not self.sound_session.active:return
        if not self.demo and self.presence.value is False:
            self.stop_key_sounds();self.sound_message("Teclado desconectado. Sonidos detenidos.");return
        try:self.sound_session.poll(shared=self.game_input is not None,demo=self.demo)
        except Exception:self.stop_key_sounds();self.sound_message("Entrada del TS61 o audio no disponible.")

    def start_music_service(self):
        if WINDOWS or self.demo or self.lease is None:
            self.set_status("Servicio systemd solo en Linux real.");return
        if messagebox.askyesno(tr("Activar servicio musical"),tr("Se cerrará la ventana y continuará la música. No se activa al iniciar sesión."),parent=self.root):
            self.close(systemd=True)

    def stop_music_service(self):
        if WINDOWS or self.demo:return
        try:
            subprocess.run(["systemctl","--user","stop",review.SERVICE],capture_output=True,timeout=5,check=True)
            self.set_status("Servicio musical detenido")
        except (OSError,subprocess.SubprocessError):self.set_status("No se pudo detener el servicio musical")

    def measure_input_rate(self):
        if WINDOWS or self.demo or not startup_setup.option(CONFIG,"gamer_allowed") or self.mode.get()=="Gamer":
            self.set_status("Activa el permiso Gamer en Linux y detén Gamer antes de medir.");return
        if not messagebox.askyesno(tr("Medir eventos de teclado"),tr("Pulsa teclas durante 5 segundos. Solo se cuentan eventos; no es la tasa USB real."),parent=self.root):return
        devices=[]
        try:
            from evdev import InputDevice,ecodes
            from reactive import linux_keyboard_paths
            for path in linux_keyboard_paths():devices.append(InputDevice(str(path)))
            if not devices:raise RuntimeError()
        except Exception:
            for dev in devices:dev.close()
            self.set_status("Entrada evdev no disponible.");return
        end=time.monotonic()+5;count=0;begin=time.monotonic()
        def sample():
            nonlocal count
            keep=False
            try:
                if not startup_setup.option(CONFIG,"gamer_allowed"):return
                for dev in devices:
                    try:
                        for event in dev.read():
                            if event.type==ecodes.EV_KEY and event.value==1:count+=1
                    except BlockingIOError:pass
                if time.monotonic()<end:
                    self.root.after(50,sample);keep=True;return
                self.set_status(tr("Eventos observados: {rate:.1f}/s (no polling USB)",rate=count/max(.01,time.monotonic()-begin)))
            except OSError:self.set_status("Entrada evdev no disponible.")
            finally:
                if not keep:
                    for dev in devices:dev.close()
        self.root.after(0,sample)

    def update_media(self):
        track=self.media.track
        data=track.artwork if track is not None else None
        if data!=self.media_cover_data:
            self.media_cover_data=data;self.media_cover_photo=None
            if data:
                try:
                    from PIL import Image,ImageTk
                    import io
                    with Image.open(io.BytesIO(data)) as im:
                        im.thumbnail((46,46),Image.Resampling.LANCZOS)
                        self.media_cover_photo=ImageTk.PhotoImage(im.copy(),master=self.root)
                except (ImportError,OSError,ValueError,tk.TclError):pass
            self.media_art_label.config(image=self.media_cover_photo if self.media_cover_photo is not None else "",
                                        text="" if self.media_cover_photo is not None else "♫")
        if track is None:
            self.media_title.set(tr("Sin reproducción detectada"))
            self.media_detail.set(tr("Metadatos del reproductor"))
            self.media_status.set("—")
        else:
            self.media_title.set(track.title[:70]+("…" if len(track.title)>70 else ""))
            detail=" · ".join(v for v in (track.artist,track.player) if v)
            self.media_detail.set(detail[:90]+("…" if len(detail)>90 else ""))
            self.media_status.set(tr("Reproduciendo") if track.playing else tr("En pausa"))

    def tick(self):
        if getattr(self,"closing",False):return
        now=time.monotonic();self.poll_future();self.update_macro();self.poll_key_sounds()
        if now>=self.next_media:
            self.next_media=now+1
            self.update_media();self.update_presence()
            if self.page=="Inicio":self.update_dashboard()
        if getattr(self,"native_pending",None) is not None and self.future is None:
            action,self.native_pending=self.native_pending,None;self.submit(action)
        if self.pending and self.future is None:
            self.pending=False;self.apply(quiet=True)
        if self.mode.get()=="Música":self.audio_step(now)
        elif self.mode.get()=="Gamer":self.gamer_step(now)
        self.root.after(2,self.tick)

    def fps_changed(self,*_):
        value=self.fps.get()
        if value=="120" and self.last_fps!="120":
            if not messagebox.askyesno(tr("120 FPS · Avanzado"),tr("120 FPS aumenta el tráfico USB y el uso de CPU. No se garantiza esa velocidad. ¿Continuar?"),parent=self.root):
                self.fps.set(self.last_fps);return
        self.last_fps=value
        self.next_frame=0.0;self.request_save()

    def update_style_info(self):
        n=self.style_name.get();self.style_info.set(f"{tr(n)}  ·  {tr(STYLES[n][0])}" if n in STYLES else "")

    def set_style(self,name):
        if name not in STYLES:return
        self.style_name.set(name);self.update_style_info()
        iid="st:"+name
        if self.tree.exists(iid):
            self.tree.selection_set(iid);self.tree.see(iid)

    def on_tree(self,ev=None):
        sel=self.tree.selection()
        if not sel:return
        iid=sel[0]
        if iid.startswith("st:"):
            self.style_name.set(iid[3:]);self.update_style_info();self.request_save()
        else:self.tree.item(iid,open=not self.tree.item(iid,"open"))

    def on_tree_double(self,ev=None):
        sel=self.tree.selection()
        if sel and sel[0].startswith("st:") and self.mode.get()!="Música":self.start_audio()

    def paint_audio_buttons(self):
        for b,c in zip(self.audio_btns,self.song_colors_preview or self.audio_colors):
            fg="#ffffff" if lum(color(c))<150 else "#111111";b.configure(bg=c,fg=fg,activebackground=c,activeforeground=fg)

    def choose_audio_color(self,n):
        c=self.pick_color(self.audio_colors[n])
        if c:self.audio_colors[n]=c;self.audio_source.set("Manual");self.song_colors_preview=None;self.music_source_changed();self.paint_audio_buttons()

    def set_audio_palette(self,name):
        self.audio_colors[:]=AUDIO_PALETTES[name];self.audio_source.set("Manual");self.song_colors_preview=None;self.music_source_changed();self.paint_audio_buttons()

    # ───────────────────────────── perfil ─────────────────────────────
    def profile(self):
        return {"version":1,"calibrated_map":self.calibrated_map if self.calibrated_map==self.mapping else None,"map":self.mapping,"colors":self.palette,"brightness":self.brightness.get(),"audio_fps":int(self.fps.get()),
            "audio_colors":self.audio_colors.copy(),"audio_source":self.audio_source.get(),"game_style":self.game_style.get(),"game_colors":self.game_colors.copy(),"game_duration":self.game_duration.get(),"game_ambient":self.game_ambient.get(),"game_source":self.game_source.get(),"fnf_keys":self.fnf_keys.copy(),"fnf_colors":self.fnf_colors.copy(),"fnf_idle":self.fnf_idle.get(),"audio_style":self.style_name.get(),"sensitivity":self.sens.get(),"speed":self.speed.get(),
            **self.macro_profile(),
            "music_smooth":self.music_smooth.get(),"game_smooth":self.game_smooth.get(),
            "media_read":self.media_read.get(),"media_art":self.media_art.get(),"fnf_offset":self.fnf_offset.get(),
            "auto_cycle":self.auto_cycle.get(),"cycle_secs":self.cycle_secs.get(),"background_audio":self.keep_audio.get(),"background_game":self.keep_game.get(),"theme":self.theme_name,"theme_revision":THEME_REVISION,"language":self.language}

    def apply_profile(self,obj):
        obj=validate_music_profile(obj)
        self.load_macro_profile(obj)
        self.media_read.set(obj["media_read"]);self.media_art.set(obj["media_art"]);self.fnf_offset.set(obj["fnf_offset"])
        self.fps.set(str(obj["audio_fps"]));self.last_fps=self.fps.get();self.audio_colors[:]=obj["audio_colors"];self.style_name.set(obj["audio_style"])
        self.music_smooth.set(obj["music_smooth"]);self.game_smooth.set(obj["game_smooth"])
        self.sens.set(obj["sensitivity"]);self.speed.set(obj["speed"]);self.cycle_secs.set(obj["cycle_secs"])
        self.auto_cycle.set(obj["auto_cycle"]);self.keep_audio.set(obj["background_audio"]);self.keep_game.set(obj["background_game"])
        self.audio_source.set(obj["audio_source"]);self.game_style.set(obj["game_style"]);self.game_colors[:]=obj["game_colors"];self.game_duration.set(obj["game_duration"]);self.game_ambient.set(obj["game_ambient"])
        self.game_source.set(obj["game_source"]);self.fnf_keys[:]=obj["fnf_keys"];self.fnf_colors[:]=obj["fnf_colors"];self.fnf_idle.set(obj["fnf_idle"])
        self.mapping=obj["map"];self.calibrated_map=obj.get("calibrated_map") if obj.get("calibrated_map")==self.mapping else None;self.update_map_status();self.palette=obj["colors"];self.brightness.set(obj["brightness"])
        self.raw.set(self.mapping[self.focus])

    def sync_ui(self):
        self.update_fnf_summary();self.paint_game_buttons();self.paint_audio_buttons();self.set_style(self.style_name.get());self.update_style_info();self.refresh()
        if self.mode.get()=="Gamer":self.gamer_source_changed()

    def request_save(self):
        if self.save_job:self.root.after_cancel(self.save_job)
        self.save_job=self.root.after(500,self.save)

    def save(self):
        self.save_job=None
        try:
            CONFIG.parent.mkdir(parents=True,exist_ok=True)
            tmp=CONFIG.with_suffix(".tmp");tmp.write_text(json.dumps(self.profile(),indent=2));tmp.replace(CONFIG)
        except OSError as e:self.set_status(str(e))

    def export(self):
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[(tr("Perfil JSON"),"*.json")])
        if path:
            try:Path(path).write_text(json.dumps(self.profile(),indent=2));self.set_status("Perfil exportado")
            except OSError as e:self.set_status(str(e))

    def load(self):
        path=filedialog.askopenfilename(filetypes=[(tr("Perfil JSON"),"*.json")])
        if path:
            try:
                obj=validate_music_profile(review.read_profile(path))
                # Imports never grant new permissions, certify physical calibration, or enable media reads.
                obj.update(media_read=self.media_read.get(),media_art=self.media_art.get(),calibrated_map=None)
                obj=validate_music_profile(obj)
                self.apply_profile(obj);self.sync_ui();self.changed();self.set_status("Perfil cargado")
            except (OSError,ValueError,KeyError,TypeError) as e:self.set_status("Perfil inválido: "+str(e))

    def theme_picker(self):
        existing=getattr(self,"theme_dialog",None)
        if existing is not None and existing.winfo_exists():
            existing.lift();return
        win=self.theme_dialog=tk.Toplevel(self.root)
        win.title(tr("FuryTS61 UNO · Apariencia"));win.configure(bg=BG);win.transient(self.root)
        win.resizable(False,False)
        content=tk.Frame(win,bg=BG,padx=18,pady=14);content.pack(fill="both",expand=True)
        label(content,"Elige tu tema",18,FG,True,bg=BG).pack(anchor="w")
        label(content,"La apariencia no cambia los colores físicos del teclado.",10,MUTED,bg=BG).pack(anchor="w",pady=(2,12))
        grid=tk.Frame(content,bg=BG);grid.pack(fill="both",expand=True)
        chosen=tk.StringVar(value=self.theme_name);cards={}
        footer=tk.Frame(content,bg=BG);footer.pack(fill="x",pady=(12,0))
        current=tk.StringVar()
        label(footer,var=current,fg=MUTED,bg=BG).pack(side="left")
        def select_theme(name):
            chosen.set(name)
            current.set(tr("Actual: ")+tr(name) if name==self.theme_name else tr("Seleccionado: ")+tr(name))
            for n,card_widget in cards.items():
                card_widget.configure(highlightbackground=ACCENT2 if n==name else LINE)
            apply_btn.configure(state="disabled" if name==self.theme_name else "normal")
        def apply_choice():
            name=chosen.get()
            if name==self.theme_name:win.destroy();return
            if self.audio and not messagebox.askyesno(tr("Cambiar tema"),tr("Se detendrá el visualizador musical para cambiar el tema. ¿Continuar?"),parent=win):return
            win.destroy();self.set_theme(name)
        apply_btn=button(footer,"Aplicar tema",apply_choice,"accent");apply_btn.pack(side="right")
        button(footer,"Cancelar",win.destroy).pack(side="right",padx=(0,8))
        for n,(name,(palette,accent,accent2,light,retro)) in enumerate(THEMES.items()):
            b,p,c,c2,line,fg,muted,hover,canvas,board=palette
            frame=tk.Frame(grid,bg=CARD,highlightthickness=2,highlightbackground=LINE,cursor="hand2")
            frame.grid(row=n//3,column=n%3,padx=5,pady=3,sticky="nsew");cards[name]=frame
            preview=tk.Canvas(frame,width=208,height=76,bg=b,highlightthickness=0,cursor="hand2")
            preview.pack(fill="x",padx=4,pady=4)
            preview.create_rectangle(4,5,204,71,fill=c,outline=line)
            preview.create_rectangle(4,5,204,19,fill=p,outline=line)
            preview.create_rectangle(12,10,54,14,fill=accent,outline="")
            preview.create_rectangle(13,26,137,65,fill=board,outline=line)
            for row in range(3):
                for col in range(10):
                    x=18+col*11.6;y=30+row*10
                    fill=accent if (row+col)%4==0 else c2
                    preview.create_rectangle(x,y,x+9,y+8,fill=fill,outline=line if retro else "")
            preview.create_rectangle(145,26,197,65,fill=c2,outline=line)
            preview.create_rectangle(151,33,191,40,fill=accent,outline="")
            preview.create_rectangle(151,46,184,48,fill=muted,outline="")
            preview.create_rectangle(151,54,191,59,fill=accent2,outline="")
            caption=label(frame,name,10,FG,True,bg=CARD,cursor="hand2");caption.pack(anchor="w",padx=8,pady=(0,6))
            if name==self.theme_name:caption.configure(text=tr(name)+tr("  (actual)"))
            for widget in (frame,preview,caption):widget.bind("<Button-1>",lambda e,n=name:select_theme(n))
            frame.bind("<Double-Button-1>",lambda e,n=name:(select_theme(n),apply_choice()))
        select_theme(self.theme_name)
        win.bind("<Escape>",lambda e:win.destroy())
        win.bind("<Return>",lambda e:apply_choice())
        win.update_idletasks()
        win.geometry("+%d+%d"%(max(0,self.root.winfo_rootx()+(self.root.winfo_width()-win.winfo_reqwidth())//2),max(0,self.root.winfo_rooty()+(self.root.winfo_height()-win.winfo_reqheight())//2)))
        win.grab_set();win.focus_set()

    def confirm_theme(self,name):
        if name==self.theme_name:return
        if self.audio and not messagebox.askyesno(tr("Cambiar tema"),tr("Se detendrá el visualizador musical. ¿Continuar?"),parent=self.root):return
        self.set_theme(name)

    def set_language(self,code):
        if code not in LANGUAGES or code==self.language:return
        if self.mode.get()=="Música" and not messagebox.askyesno(tr("Cambiar idioma"),tr("Se detendrá el visualizador musical para cambiar el idioma. ¿Continuar?"),parent=self.root):return
        self.language=code
        self.close(restart=True)

    def set_theme(self,name):
        if name not in THEMES or name==self.theme_name:return
        self.theme_name=name;self.close(restart=True)

    # ───────────────────────────── ciclo de vida ─────────────────────────────
    def close(self,restart=False,systemd=False):
        if getattr(self,"closing",False):return
        if not self.macro_runner.stop():
            self.set_status(tr("Esperando que se suelten las teclas…"));return
        self.closing=True
        self.stop_key_sounds()
        active=self.mode.get()
        keep=not restart and not systemd and not self.demo and self.lease is not None and ((active=="Música" and self.keep_audio.get()) or (active=="Gamer" and self.keep_game.get()))
        mode="gamer" if active=="Gamer" else "music"
        profile=self.profile()
        if self.audio:self.audio.stop();self.audio=None
        if self.game_input:self.game_input.stop();self.game_input=None
        self.song.stop()
        self.save();self.executor.shutdown(wait=True,cancel_futures=True)
        released=self.link.release()
        self.link.close()
        if released is False and not keep:
            messagebox.showwarning("FuryTS61 UNO",tr("No se pudo confirmar el retorno al modo nativo. Reconecta el teclado."),parent=self.root)
        if keep:
            try:launch_background(self.lease,profile,mode=mode)
            except Exception as exc:
                if self.lease.fd is None:
                    messagebox.showerror(tr(active),tr("Error en segundo plano: ")+tr_error(exc),parent=self.root)
                    self.media.stop();self.root.destroy();return
                self.closing=False
                self.executor=concurrent.futures.ThreadPoolExecutor(max_workers=1)
                self.future=None;self.pending=False;self.stop_audio(False)
                try:self.link.run(lambda k:k.restore_native());self.link.close()
                except Exception:pass
                self.set_status("Error en segundo plano: "+str(exc))
                messagebox.showerror(tr(active),tr("Error en segundo plano: ")+tr_error(exc),parent=self.root)
                return
        if self.lease:
            if not keep:self.lease.write({"role":"stopped","reason":"gui-exit"})
            self.lease.close()
        self.media.stop()
        if systemd:
            try:subprocess.run(review.service_command(app_command()),capture_output=True,text=True,timeout=6,check=True)
            except (OSError,subprocess.SubprocessError):
                messagebox.showerror("FuryTS61 UNO",tr("No se inició el servicio musical. Abre UNO para reintentar."),parent=self.root)
        if restart:
            if WINDOWS or getattr(sys,"frozen",False):
                env=os.environ.copy();env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
                try:subprocess.Popen(app_command(*sys.argv[1:]),env=env)
                except OSError as exc:messagebox.showerror(tr("Error"),str(exc),parent=self.root)
            else:os.execv(sys.executable,[sys.executable]+sys.argv)
        console=getattr(self.root,"_diagnostic_console",None)
        if not restart and console is not None and console.winfo_exists():
            self.root.after(450,self.root.destroy)
        else:self.root.destroy()

    def resume_music(self):
        try:
            profile,self.resume_profile=self.resume_profile,None
            if profile is None:return
            self.apply_profile(profile);self.sync_ui()
            if profile.get("resume_mode")=="gamer":self.show_page("Gamer");self.start_gamer()
            else:self.show_page("Música");self.start_audio()
        except (ValueError,TypeError,KeyError) as exc:self.set_status(str(exc))

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.root.after(2,self.tick)
        if not self.demo:
            self.media_preferences(save=False);self.presence.start()
        self.root.after(300,self.connect)
        try:self.root.mainloop()
        finally:self.macro_runner.stop();self.presence.stop();self.media.stop();self.sound_session.stop()

def setup_firmware_probe():
    if startup_setup.device_present() is False:return hw.Report("absent")
    lease=PlaybackLease()
    try:
        if not lease.acquire():return hw.Report("busy")
        try:
            with HIDPersistent() as device:return device.probe_firmware()
        except PermissionError:return hw.Report("permission")
        except Exception:return hw.Report("unknown")
    finally:lease.close()

def main():
    i18n.set_language(saved_language(CONFIG))
    p=argparse.ArgumentParser(description=tr("FuryTS61 UNO: iluminación del FuryCube RFG61"))
    p.add_argument("command",nargs="?",choices=["gui","udev-rule","udev-rule-gamer","music-status","music-stop","playback-status","playback-stop","music-worker","music-session","device-info","self-test-media"],default="gui")
    p.add_argument("--demo",action="store_true",help=tr("Simula el teclado (para probar la interfaz sin hardware)"))
    p.add_argument("--lease-fd",type=int,help=argparse.SUPPRESS)
    p.add_argument("--token",help=argparse.SUPPRESS)
    p.add_argument("--advanced",action="store_true",help="Enable diagnostic output (no key or media contents)")
    a=p.parse_args()
    if a.advanced:diag.enable(stdout=True)
    if a.command in ("udev-rule","udev-rule-gamer"):
        if WINDOWS:sys.exit("Windows uses the built-in HID driver; udev is Linux-only.")
        print(UDEV if a.command=="udev-rule" else hw.UDEV_GAMER);return
    if a.command=="self-test-media":
        from PIL import Image
        if WINDOWS:
            import winrt.runtime, winrt.windows.media.control, winrt.windows.storage.streams
        print("Media dependencies available");return
    if a.command=="device-info":
        if WINDOWS:
            try:
                import hid
                from windows_backend import vendor_interfaces
                found=vendor_interfaces(hid)
                print(f"FuryCube TS61/RFG61 (0603:0061), compatible vendor HID interfaces: {len(found)}")
                for device in found:print(f"Usage {device['usage_page']:04x}:{device['usage']:04x}; interface {device.get('interface_number',-1)}")
            except ImportError:sys.exit(tr("Falta hidapi. Instala requirements-windows.txt."))
        else:
            try:print(f"FuryCube TS61/RFG61 (0603:0061): {discover()}")
            except RuntimeError as exc:print(tr_error(exc))
        return
    if a.command in ("music-status","music-stop","playback-status","playback-stop"):
        try:return background_command(a.command)
        except (OSError,ValueError,RuntimeError) as exc:sys.exit(tr_error(exc))
    if a.command=="music-session":
        try:return music_session()
        except (OSError,ValueError,RuntimeError,KeyError) as exc:sys.exit(tr_error(exc))
    if a.command=="music-worker":
        if (not WINDOWS and a.lease_fd is None) or a.token is None:p.error("Internal worker requires a valid lease")
        return run_background_worker(a.lease_fd,a.token)
    if tk is None:sys.exit(tr("Falta tkinter. Instala Python con Tcl/Tk.") if WINDOWS else tr("Falta tkinter (en Arch/CachyOS: sudo pacman -S tk)"))
    if not startup_setup.complete(CONFIG):
        if not startup_setup.run_wizard(CONFIG,THEMES,DEFAULT_THEME,THEME_REVISION,i18n.LANG,saved_theme(),ASSETS,demo=a.demo,firmware_probe=setup_firmware_probe):return
        i18n.set_language(saved_language(CONFIG))
    if a.demo:
        theme=saved_theme();apply_theme(theme);Studio(True,theme).run();return
    lease=PlaybackLease()
    try:
        resume=enter_gui(lease)
        theme=saved_theme();apply_theme(theme);Studio(False,theme,lease,resume).run()
    except (OSError,ValueError,RuntimeError) as exc:sys.exit(tr_error(exc))
    finally:lease.close()

if __name__=="__main__":sys.exit(main())
