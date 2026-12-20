"""Optional media artwork + audio-derived colors; no audio or metadata logs."""
import asyncio
import base64
import binascii
import re
import time
import colorsys
import hashlib
import io
import math
import os
from pathlib import Path
import shutil
import subprocess
import diagnostics as diag
import sys
import threading
import urllib.parse
import urllib.request

SOURCES=("Manual", "Espectro automático", "Portada del álbum", "Portada + ritmo")
COVER_SOURCES=("Portada del álbum","Portada + ritmo")
MAX_IMAGE_BYTES=8*1024*1024
# Only read media artwork supplied by a player: local images or known artwork
# CDNs. No credential headers, cookies, arbitrary remote URLs or redirects.
_ART_HOSTS={"i.scdn.co","image-cdn-ak.spotifycdn.com","image-cdn-fa.spotifycdn.com",
            "i.ytimg.com","i1.ytimg.com","i2.ytimg.com","i3.ytimg.com","i4.ytimg.com",
            "lh3.googleusercontent.com","is1-ssl.mzstatic.com","is2-ssl.mzstatic.com",
            "is3-ssl.mzstatic.com","is4-ssl.mzstatic.com","is5-ssl.mzstatic.com",
            "resources.tidal.com","e-cdns-images.dzcdn.net","cdn-images.dzcdn.net"}

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def artwork_bytes(url):
    # Some media sessions supply inline thumbnails or Spotify image URIs.
    # Size-check before decoding; no arbitrary online lookup.
    if url.startswith("data:"):
        header,sep,encoded=url.partition(",")
        if not sep or header.lower() not in ("data:image/png;base64","data:image/jpeg;base64","data:image/webp;base64","data:image/gif;base64"):
            return None
        if len(encoded)>((MAX_IMAGE_BYTES+2)//3)*4:return None
        try:data=base64.b64decode(encoded,validate=True)
        except (binascii.Error,ValueError):return None
        return data if 0<len(data)<=MAX_IMAGE_BYTES else None
    if re.fullmatch(r"spotify:image:[a-fA-F0-9]{40}",url):
        url="https://i.scdn.co/image/"+url.rsplit(":",1)[1]
    p=urllib.parse.urlparse(url)
    if p.scheme=="file" and p.netloc in ("","localhost"):
        path=Path(urllib.parse.unquote(p.path))
        if not path.is_file() or path.stat().st_size>MAX_IMAGE_BYTES:return None
        with path.open("rb") as f:data=f.read(MAX_IMAGE_BYTES+1)
    elif p.scheme=="https" and p.hostname in _ART_HOSTS and p.port in (443,None) and not p.username and not p.password:
        opener=urllib.request.build_opener(_NoRedirect(),urllib.request.ProxyHandler({}))
        with opener.open(urllib.request.Request(url,headers={"Accept":"image/*","User-Agent":"FuryRGB/3.7"}),timeout=4) as f:
            if not f.headers.get("Content-Type","").startswith("image/"):return None
            data=f.read(MAX_IMAGE_BYTES+1)
    else:return None
    return data if 0<len(data)<=MAX_IMAGE_BYTES else None

def _hex(rgb):
    return "#%02x%02x%02x"%tuple(round(max(0,min(255,v))) for v in rgb)
def _rgb(s):return tuple(bytes.fromhex(s[1:]))
def _hsv(h,s,v):return _hex(tuple(255*x for x in colorsys.hsv_to_rgb(h%1,s,v)))

def energy_palette_levels(rms, normalized):
    """Relative band energy before independent AGC, scaled by envelope.
    The animation still uses its original normalized brightness levels.
    """
    raw=tuple(max(0,float(v)) for v in rms)
    peak=max(raw)
    if peak<.002:return (0.0,0.0,0.0)
    amp=max(0,min(1,max(normalized)))
    return tuple(amp*v/peak for v in raw)

def spectrum_colors(levels):
    b,m,h=(max(0,min(1,float(v))) for v in levels)
    total=max(.01,b+m+h)
    # Relative spectral balance shifts the hue; loudness remains the effect's
    # own brightness envelope, so quiet passages don't invent a beat.
    center=(b*.02+m*.35+h*.66)/total
    return (_hsv(center,.95,1),_hsv(center+.16,.85,1),
            _hsv(center+.38,.8,1),_hsv(center+.58,.65,1))

def extract_palette(data):
    if not data or len(data)>MAX_IMAGE_BYTES:return None
    from PIL import Image
    with Image.open(io.BytesIO(data)) as im:
        if im.width*im.height>20_000_000:return None
        im.thumbnail((96,96))
        q=im.convert("RGB").quantize(colors=12)
        pal=q.getpalette();counts=q.getcolors()
        if not pal or not counts:return None
        candidates=[]
        for count,index in counts:
            rgb=tuple(pal[3*index:3*index+3])
            h,s,v=colorsys.rgb_to_hsv(*(x/255 for x in rgb))
            if v<.18 or s<.25:continue
            candidates.append((count*(.4+.6*s)*(.5+.5*v),rgb,h,s,v))
        if not candidates:return None
        candidates.sort(reverse=True)
        selected=[]
        for item in candidates:
            if all(math.dist(item[1],old[1])>65 for old in selected):
                selected.append(item)
            if len(selected)==4:break
        out=[]
        for _,_,h,s,v in selected:
            out.append(_hsv(h,s,max(.45,min(1,v*1.25))))
        if not out:return None
        # When the cover is monochrome use shades of the same color rather
        # than inventing unrelated colors.
        while len(out)<4:
            src=_rgb(out[len(out)%len(selected)])
            out.append(_hex(tuple(x*(.92 if len(out)%2 else .84) for x in src)))
        return tuple(out)

def _command(args):
    diag.record("RUN playerctl (contents excluded)")
    try:
        r=subprocess.run(args,capture_output=True,text=True,timeout=2,check=False)
        return r.stdout.strip() if r.returncode==0 else ""
    except (OSError,subprocess.TimeoutExpired):return ""

class LinuxArtwork:
    def __init__(self):self.key=None;self.palette=None;self.retry_at=0
    def get(self):
        if not shutil.which("playerctl"):return None
        rows=_command(["playerctl","--all-players","metadata","--format","{{status}}\t{{mpris:artUrl}}"]).splitlines()
        urls=[row.split("\t",1)[1] for row in rows
              if row.startswith("Playing\t") and row.split("\t",1)[1]]
        now=time.monotonic()
        if not urls:self.key=None;self.palette=None;return None
        # Use a valid cover from a playing session, not the first broken URL.
        for url in urls:
            stamp=""
            try:
                parsed=urllib.parse.urlparse(url)
                if parsed.scheme=="file" and parsed.netloc in ("","localhost"):
                    stamp=str(Path(urllib.parse.unquote(parsed.path)).stat().st_mtime_ns)
            except OSError:pass
            key=hashlib.sha256((url+"\0"+stamp).encode()).digest()
            if key==self.key and self.palette is not None:return self.palette
            if key==self.key and now<self.retry_at:continue
            try:
                palette=extract_palette(artwork_bytes(url))
            except Exception:palette=None
            if palette:
                self.key=key;self.palette=palette;return palette
        self.key=key;self.palette=None;self.retry_at=now+8
        return None
    def close(self):pass

class WindowsArtwork:
    def __init__(self):
        import winrt.runtime as runtime
        # Import explicit WinRT projection modules for packaging and type resolution.
        import winrt.windows.foundation
        import winrt.windows.foundation.collections
        import winrt.windows.media
        import winrt.windows.media.control as control
        import winrt.windows.storage.streams as streams
        self.runtime=runtime;self.control=control;self.streams=streams
        self.key=None;self.palette=None;self.retry_at=0
        runtime.init_apartment(runtime.ApartmentType.MULTI_THREADED)
    async def _get(self):
        manager=await self.control.GlobalSystemMediaTransportControlsSessionManager.request_async()
        session=manager.get_current_session()
        playing=self.control.GlobalSystemMediaTransportControlsSessionPlaybackStatus.PLAYING
        if session is None or session.get_playback_info().playback_status!=playing:
            session=next((s for s in manager.get_sessions()
                          if s.get_playback_info().playback_status==playing),None)
        if session is None:self.key=None;self.palette=None;return None
        props=await session.try_get_media_properties_async()
        key=hashlib.sha256((session.source_app_user_model_id+"\0"+props.title+"\0"+props.artist+"\0"+props.album_title).encode()).digest()
        if key==self.key and (self.palette is not None or time.monotonic()<getattr(self,"retry_at",0)):return self.palette
        self.key=None;self.palette=None
        if props.thumbnail is not None:
            stream=await props.thumbnail.open_read_async()
            try:
                n=int(stream.size)
                if 0<n<=MAX_IMAGE_BYTES:
                    reader=self.streams.DataReader(stream.get_input_stream_at(0))
                    try:
                        count=await reader.load_async(n)
                        if count==n:
                            data=bytearray(n);reader.read_bytes(data)
                            self.palette=extract_palette(data)
                    finally:reader.close()
            finally:stream.close()
        self.key=key;self.retry_at=time.monotonic()+8
        return self.palette
    def get(self):
        return asyncio.run(asyncio.wait_for(self._get(),timeout=5))
    def close(self):self.runtime.uninit_apartment()

def rhythmic_cover(cover,levels):
    """Interpolate only between colors actually extracted from the cover.
    A strong bass tends toward the first swatch; treble toward the next.
    This is a visual interpretation, not an inferred objective song color.
    """
    if levels is None:return tuple(cover)
    b,m,h=(max(0,min(1,float(x))) for x in levels)
    total=b+m+h
    if total<.025:return tuple(cover)
    offset=(m*.8+h*1.65)/total
    shift=min(.85,max(b,m,h))*.85
    out=[]
    for i,c in enumerate(cover):
        n=int(offset);fraction=offset-n
        a,z=_rgb(cover[(i+n)%4]),_rgb(cover[(i+n+1)%4])
        mixed=tuple(x+(y-x)*fraction for x,y in zip(a,z))
        out.append(_hex(tuple(x+(y-x)*shift for x,y in zip(_rgb(c),mixed))))
    return tuple(out)

class SongPalette:
    """One slow artwork thread, plus inexpensive audio palette blending."""
    def __init__(self, provider_factory=None, artwork_enabled=True):
        self.artwork_enabled=artwork_enabled;self.last_frame=None;self.float_palette=None
        self.factory=provider_factory or (WindowsArtwork if sys.platform=="win32" else LinuxArtwork)
        self.cover=None;self.thread=None;self.halt=threading.Event()
        self.source="Manual";self.current=None;self.origin="Manual";self.lock=threading.Lock()
    def configure(self,source):
        if source==self.source:return
        self.source=source;self.current=None;self.float_palette=None;self.last_frame=None;self.origin="Manual"
        if source in COVER_SOURCES and self.artwork_enabled:
            self.stop()
            self.halt=threading.Event()
            self.thread=threading.Thread(target=self._poll,args=(self.halt,),daemon=True,name="FuryRGB artwork")
            self.thread.start()
        else:self.stop()
    def set_artwork(self,enabled):
        source=self.source;self.stop();self.artwork_enabled=bool(enabled);self.source="Manual";self.configure(source)
    def _poll(self,halt):
        provider=None
        try:
            provider=self.factory()
            while not halt.is_set():
                try:value=provider.get()
                except Exception:value=None
                with self.lock:
                    if not halt.is_set() and halt is self.halt:self.cover=value
                halt.wait(4)
        except Exception:pass # metadata / Pillow optional; audio fallback stays active
        finally:
            if provider:
                try:provider.close()
                except Exception:pass
    def stop(self):
        with self.lock:
            self.halt.set();self.cover=None
        # Do not block the UI on a slow artwork provider.
        self.thread=None
    def colors(self,levels,manual):
        if self.source=="Manual":
            self.origin="Manual";return tuple(manual)
        with self.lock:cover=self.cover if self.source in COVER_SOURCES else None
        if cover:
            self.origin=self.source
            target=rhythmic_cover(cover,levels) if self.source=="Portada + ritmo" else cover
        elif self.source in COVER_SOURCES:
            self.origin="Manual";target=tuple(manual)
        elif levels is not None and max(levels)>.01:
            self.origin="Espectro automático";target=spectrum_colors(levels)
        else:
            # No detected sound/cover: keep the last derived palette or manual colors.
            if self.current is not None:return self.current
            self.origin="Manual";target=tuple(manual)
        now=time.monotonic()
        alpha=1-math.exp(-max(0,now-(self.last_frame or now))/.5)
        self.last_frame=now
        if self.float_palette is None:self.float_palette=tuple(tuple(map(float,_rgb(c))) for c in target)
        else:self.float_palette=tuple(tuple(a+(b-a)*alpha for a,b in zip(x,_rgb(y))) for x,y in zip(self.float_palette,target))
        self.current=tuple(_hex(c) for c in self.float_palette)
        return self.current
