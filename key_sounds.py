"""Optional local key sound effects. No key identity, audio capture, log or HID I/O."""
import array
import functools
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

RATE=44100
MAX_SECONDS=3
MAX_FILE_BYTES=24*1024*1024
MAX_PCM_BYTES=RATE*MAX_SECONDS*2
PRESETS=("Pedo caricaturesco","Clic mecánico","Pop","Campana","Bip retro","Burbuja","Láser","Tecla suave")
CUSTOM="Sonido importado"
# Fixed demuxers exclude playlist/URL formats. FFmpeg is optional and not distributed.
FORMATS={
    ".wav":"wav",".wave":"wav",".mp3":"mp3",".mp2":"mp3",".ogg":"ogg",".oga":"ogg",
    ".opus":"ogg",".flac":"flac",".aif":"aiff",".aiff":"aiff",".aifc":"aiff",
    ".au":"au",".snd":"au",".aac":"aac",".m4a":"mov",".mp4":"mov",
    ".wma":"asf",".mka":"matroska",".webm":"matroska",".caf":"caf",
    ".ac3":"ac3",".amr":"amr",
}
COMMON={".wav",".wave",".mp3",".ogg",".oga",".opus",".flac",".aif",".aiff",".aifc",".au",".snd",".caf"}
class SoundError(RuntimeError):pass

def limit_pcm(raw):
    """16-bit mono, little-endian, bounded loudness and duration."""
    if not raw or len(raw)>MAX_PCM_BYTES or len(raw)%2:raise SoundError("Audio vacío o demasiado largo.")
    samples=array.array("h");samples.frombytes(raw)
    if sys.byteorder!="little":samples.byteswap()
    peak=max(abs(v) for v in samples)
    if peak>12000:
        scale=12000/peak
        samples=array.array("h",(round(v*scale) for v in samples))
    if sys.byteorder!="little":samples.byteswap()
    return samples.tobytes()

@functools.lru_cache(maxsize=len(PRESETS))
def synthesize(name):
    """Original non-musical sound effects generated from math/noise, not samples."""
    if name not in PRESETS:raise SoundError("Sonido no disponible.")
    duration={"Pedo caricaturesco":.42,"Clic mecánico":.075,"Pop":.13,"Campana":.62,
              "Bip retro":.16,"Burbuja":.25,"Láser":.24,"Tecla suave":.11}[name]
    noise=random.Random(470+PRESETS.index(name));samples=array.array("h");phase=0
    for i in range(int(RATE*duration)):
        t=i/RATE;progress=t/duration;env=min(1,t/.003)*min(1,(duration-t)/.018)
        if name=="Pedo caricaturesco":
            freq=75+62*(1-progress)+24*math.sin(2*math.pi*17*t)
            phase+=2*math.pi*freq/RATE
            flutter=.55+.45*math.sin(2*math.pi*21*t)**2
            val=(.62*math.sin(phase)+.19*math.sin(2*phase)+.1*math.sin(3*phase)+.09*noise.uniform(-1,1))*flutter*(1-progress)**.6
        elif name=="Clic mecánico":
            val=.65*noise.uniform(-1,1)*math.exp(-t*100)+.28*math.sin(2*math.pi*1200*t)*math.exp(-t*76)
        elif name=="Pop":
            phase+=2*math.pi*(270-180*progress)/RATE;val=math.sin(phase)*math.exp(-t*27)
        elif name=="Campana":
            val=(.65*math.sin(2*math.pi*880*t)+.25*math.sin(2*math.pi*1759*t))*math.exp(-t*7)
        elif name=="Bip retro":
            phase+=2*math.pi*(420 if progress<.5 else 640)/RATE;val=(math.sin(phase)+.16*math.sin(3*phase))*.6
        elif name=="Burbuja":
            phase+=2*math.pi*(140+600*progress**1.5)/RATE;val=math.sin(phase)*math.sin(math.pi*progress)
        elif name=="Láser":
            phase+=2*math.pi*(1600-1400*progress)/RATE;val=(math.sin(phase)+.2*math.sin(2*phase))*(1-progress)
        else:
            val=.65*math.sin(2*math.pi*170*t)*math.exp(-t*35)+.18*noise.uniform(-1,1)*math.exp(-t*65)
        samples.append(round(max(-1,min(1,val))*env*10500))
    if sys.byteorder!="little":samples.byteswap()
    return limit_pcm(samples.tobytes())

def decode_ffmpeg(path,exe):
    """Decode the first three seconds with one bounded subprocess, only on import."""
    args=[exe,"-nostdin","-hide_banner","-loglevel","error","-protocol_whitelist","file,pipe",
          "-f",FORMATS[path.suffix.lower()],"-i",str(path),"-map","0:a:0","-vn","-sn","-dn",
          "-t",str(MAX_SECONDS),"-ac","1","-ar",str(RATE),"-f","s16le","pipe:1"]
    kw={"creationflags":subprocess.CREATE_NO_WINDOW} if sys.platform=="win32" else {}
    try:
        result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=True,**kw)
        return limit_pcm(result.stdout)
    except (OSError,subprocess.SubprocessError) as exc:raise SoundError("No se pudo decodificar el audio.") from exc

def decode_soundfile(path):
    """Bundled Windows decoder for common files, reading at most three seconds."""
    try:
        import soundfile as sf
        import numpy as np
        # Use an explicitly opened local file, not a URL or playlist.
        with path.open("rb") as src, sf.SoundFile(src) as audio:
            rate=int(audio.samplerate)
            if not 8000<=rate<=192000 or not 1<=audio.channels<=8:
                raise SoundError("Formato de audio no compatible.")
            data=audio.read(frames=rate*MAX_SECONDS,dtype="float32",always_2d=True)
        if len(data)==0:raise SoundError("Audio vacío o demasiado largo.")
        mono=np.nan_to_num(data.mean(axis=1),nan=0.,posinf=0.,neginf=0.)
        n=min(RATE*MAX_SECONDS,max(1,round(len(mono)*RATE/rate)))
        resampled=np.interp(np.arange(n)*rate/RATE,np.arange(len(mono)),mono)
        pcm=(np.clip(resampled,-1,1)*32767).astype("<i2").tobytes()
        return limit_pcm(pcm)
    except ImportError as exc:raise SoundError("Instala python-soundfile o FFmpeg para importar audio.") from exc
    except SoundError:raise
    except Exception as exc:raise SoundError("No se pudo decodificar el audio.") from exc

def decode_local(path,ffmpeg=None):
    path=Path(path).expanduser()
    if path.suffix.lower() not in FORMATS:raise SoundError("Formato de audio no compatible.")
    try:
        path=path.resolve(strict=True)
        if not path.is_file() or not 0<path.stat().st_size<=MAX_FILE_BYTES:raise SoundError("Selecciona un audio local de hasta 24 MiB.")
    except OSError as exc:raise SoundError("Selecciona un audio local de hasta 24 MiB.") from exc
    # Resolved target must retain a supported extension (no playlists or devices).
    if path.suffix.lower() not in FORMATS:raise SoundError("Formato de audio no compatible.")
    exe=ffmpeg if ffmpeg is not None else shutil.which("ffmpeg")
    if exe:
        return decode_ffmpeg(path,exe)
    if path.suffix.lower() in COMMON:return decode_soundfile(path)
    raise SoundError("Este formato requiere FFmpeg.")

class Player:
    """Lazy low-latency SDL mixer. No per-key subprocess; at most four voices."""
    def __init__(self,mixer=None,clock=time.monotonic):
        self.mixer=mixer;self.clock=clock;self.sound=None;self.pcm=synthesize(PRESETS[0]);self.volume=20;self.last=-1e9;self.opened=False
    def _ensure(self):
        if self.mixer is None:
            os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
            try:from pygame import mixer
            except ImportError as exc:raise SoundError("Instala pygame para reproducir sonidos.") from exc
            self.mixer=mixer
        if not self.opened:
            try:
                self.mixer.init(frequency=RATE,size=-16,channels=1,buffer=256,allowedchanges=0)
                self.opened=True
                if self.mixer.get_init()!=(RATE,-16,1):raise SoundError("Salida de audio no disponible.")
                self.mixer.set_num_channels(4)
                self.sound=self.mixer.Sound(buffer=self.pcm);self.sound.set_volume(self.volume/250)
            except Exception as exc:
                self.close()
                raise SoundError("Salida de audio no disponible.") from exc
    def set_pcm(self,pcm):
        data=limit_pcm(pcm)
        if self.opened:
            self.mixer.stop()
            new=self.mixer.Sound(buffer=data);new.set_volume(self.volume/250)
            self.sound=new
        self.pcm=data;self.last=-1e9
    def set_volume(self,value):
        if type(value) is not int or not 0<=value<=100:raise ValueError("Invalid volume")
        self.volume=value
        if self.opened and self.sound is not None:self.sound.set_volume(self.volume/250)
    def prepare(self):self._ensure()
    def trigger(self):
        if not self.volume:return False
        now=self.clock()
        if now-self.last<.035:return False
        self._ensure()
        channel=self.mixer.find_channel(False)
        if channel is None:return False
        # Bounded polyphony and gain prevent uncontrolled accumulation.
        channel.play(self.sound);self.last=now
        return True
    def stop(self):
        if self.opened:self.mixer.stop()
    def close(self):
        if self.opened:
            try:self.mixer.stop()
            finally:self.mixer.quit()
        self.opened=False;self.sound=None;self.last=-1e9

class Session:
    """Session-only opt-in, reuses an existing Gaming listener when present."""
    def __init__(self,player=None,input_factory=None):
        self.player=player or Player();self.input_factory=input_factory
        self.reader=None;self.active=False
    def start(self,shared=False,demo=False):
        if self.active:return
        self.player.prepare()
        if not shared and not demo:
            reader=self.input_factory()
            try:reader.start()
            except Exception:
                reader.stop();self.player.close();raise
            self.reader=reader
        self.active=True
    def suspend_reader(self):
        reader,self.reader=self.reader,None
        if reader is not None:reader.stop()
    def stop(self):
        self.active=False
        try:self.suspend_reader()
        finally:self.player.close()
    def on_shared_press(self):
        if self.active:self.player.trigger()
    def poll(self,shared=False,demo=False):
        if not self.active:return
        if shared:
            self.suspend_reader();return
        if demo:return
        if self.reader is None:
            reader=self.input_factory()
            try:reader.start()
            except Exception:
                reader.stop();self.stop();raise
            self.reader=reader
        # Key values are discarded immediately; only the number of make events matters.
        events=self.reader.drain()
        if self.reader.error:
            self.stop();raise SoundError("Se desconectó la entrada del TS61.")
        for _ in events:self.player.trigger()
