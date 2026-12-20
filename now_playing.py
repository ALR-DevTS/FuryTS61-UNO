"""Read local player metadata and bounded artwork; no audio capture or history."""
import asyncio
import io
import shutil
import subprocess
import diagnostics as diag
import sys
import threading
import time
from dataclasses import dataclass, replace, field
from song_colors import artwork_bytes, MAX_IMAGE_BYTES

def clean(value):
    return " ".join(str(value or "").split())[:180]

@dataclass(frozen=True)
class Track:
    title: str
    artist: str
    player: str
    playing: bool
    artwork: bytes | None = field(default=None,repr=False,compare=False)
    art_url: str = field(default="",repr=False,compare=False)

def thumbnail_bytes(data):
    """Bound both input and decoded size; return a tiny in-memory PNG."""
    if not data or len(data)>MAX_IMAGE_BYTES:return None
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            if im.width*im.height>20_000_000:return None
            im.thumbnail((120,120),Image.Resampling.LANCZOS)
            out=io.BytesIO();im.convert("RGB").save(out,format="PNG")
            return out.getvalue()
    except Exception:return None

def pick_linux(rows):
    tracks=[]
    for line in rows.splitlines():
        parts=line.split("\t",4)
        if len(parts) not in (4,5) or parts[0] not in ("Playing","Paused"):continue
        status,player,artist,title=parts[:4]
        url=parts[4] if len(parts)==5 else ""
        if clean(title):
            tracks.append(Track(clean(title),clean(artist),clean(player),status=="Playing",art_url=url))
    return next((t for t in tracks if t.playing),tracks[0] if tracks else None)

class LinuxMedia:
    def __init__(self):self.key=None;self.cover=None;self.retry_at=0;self.artwork_enabled=True
    def get(self):
        if not shutil.which("playerctl"):return None
        try:
            diag.record("RUN playerctl metadata (contents excluded)")
            result=subprocess.run(["playerctl","--all-players","metadata","--format",
                                   "{{status}}\t{{playerName}}\t{{artist}}\t{{title}}\t{{mpris:artUrl}}"],
                                  capture_output=True,text=True,timeout=2,check=False)
            track=pick_linux(result.stdout) if result.returncode==0 else None
        except (OSError,subprocess.TimeoutExpired):track=None
        if track is None:
            self.key=None;self.cover=None;return None
        key=(track.player,track.title,track.artist,track.art_url)
        if key!=self.key:
            self.key=key;self.cover=None;self.retry_at=0
        now=time.monotonic()
        if self.artwork_enabled and track.art_url and self.cover is None and now>=self.retry_at:
            self.retry_at=now+8
            try:self.cover=thumbnail_bytes(artwork_bytes(track.art_url))
            except Exception:self.cover=None
        return replace(track,artwork=self.cover,art_url="")
    def close(self):pass

class WindowsMedia:
    def __init__(self):
        import winrt.runtime as runtime
        import winrt.windows.media.control as control
        import winrt.windows.storage.streams as streams
        self.runtime=runtime;self.control=control;self.streams=streams
        self.key=None;self.cover=None;self.retry_at=0;self.artwork_enabled=True
        runtime.init_apartment(runtime.ApartmentType.MULTI_THREADED)
    async def _cover(self,props,key):
        if key!=getattr(self,"key",None):
            self.key=key;self.cover=None;self.retry_at=0
        now=time.monotonic()
        thumb=getattr(props,"thumbnail",None)
        if thumb is not None and self.cover is None and now>=self.retry_at:
            self.retry_at=now+8
            try:
                stream=await thumb.open_read_async()
                try:
                    n=int(stream.size)
                    if 0<n<=MAX_IMAGE_BYTES:
                        reader=self.streams.DataReader(stream.get_input_stream_at(0))
                        try:
                            if await reader.load_async(n)==n:
                                data=bytearray(n);reader.read_bytes(data);self.cover=thumbnail_bytes(data)
                        finally:reader.close()
                finally:stream.close()
            except Exception:self.cover=None
        return self.cover
    async def _read(self):
        manager=await self.control.GlobalSystemMediaTransportControlsSessionManager.request_async()
        current=manager.get_current_session()
        status=self.control.GlobalSystemMediaTransportControlsSessionPlaybackStatus
        sessions=([current] if current else [])+list(manager.get_sessions())
        valid=[s for s in sessions if s.get_playback_info().playback_status in (status.PLAYING,status.PAUSED)]
        valid.sort(key=lambda s:s.get_playback_info().playback_status!=status.PLAYING)
        for session in valid:
            props=await session.try_get_media_properties_async()
            if clean(props.title):
                key=(session.source_app_user_model_id,props.title,props.artist,getattr(props,"album_title",""))
                cover=await self._cover(props,key) if getattr(self,"artwork_enabled",True) else None
                return Track(clean(props.title),clean(props.artist),clean(session.source_app_user_model_id),
                             session.get_playback_info().playback_status==status.PLAYING,artwork=cover)
        self.key=None;self.cover=None;return None
    def get(self):return asyncio.run(asyncio.wait_for(self._read(),timeout=5))
    def close(self):self.runtime.uninit_apartment()

class NowPlaying:
    def __init__(self, factory=None, interval=1.5, artwork_enabled=True):
        self.factory=factory or (WindowsMedia if sys.platform=="win32" else LinuxMedia)
        self.artwork_enabled=artwork_enabled;self.interval=interval;self.halt=threading.Event();self.track=None;self.thread=None
    def start(self):
        if self.thread and self.thread.is_alive() and not self.halt.is_set():return
        self.halt=threading.Event()
        self.thread=threading.Thread(target=self._poll,args=(self.halt,),daemon=True,name="UNO media session")
        self.thread.start()
    def _poll(self,halt):
        provider=None
        try:
            provider=self.factory()
            provider.artwork_enabled=self.artwork_enabled
            while not halt.is_set():
                try:track=provider.get()
                except Exception:track=None
                if not halt.is_set() and halt is self.halt:self.track=track
                halt.wait(self.interval)
        except Exception:pass
        finally:
            if halt is self.halt:self.track=None
            if provider:
                try:provider.close()
                except Exception:pass
    def stop(self):
        self.halt.set();self.track=None
