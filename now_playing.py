"""Read local media-session metadata only; no audio capture, history or telemetry."""
import asyncio
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass

def clean(value):
    # Keep control characters / newlines out of single-line labels.
    return " ".join(str(value or "").split())[:180]

@dataclass(frozen=True)
class Track:
    title: str
    artist: str
    player: str
    playing: bool

def pick_linux(rows):
    tracks=[]
    for line in rows.splitlines():
        parts=line.split("\t",3)
        if len(parts)!=4 or parts[0] not in ("Playing","Paused"):continue
        status,player,artist,title=parts
        if clean(title):
            tracks.append(Track(clean(title),clean(artist),clean(player),status=="Playing"))
    return next((t for t in tracks if t.playing),tracks[0] if tracks else None)

class LinuxMedia:
    def get(self):
        if not shutil.which("playerctl"):return None
        try:
            result=subprocess.run(["playerctl","--all-players","metadata","--format",
                                   "{{status}}\t{{playerName}}\t{{artist}}\t{{title}}"],
                                  capture_output=True,text=True,timeout=2,check=False)
            return pick_linux(result.stdout) if result.returncode==0 else None
        except (OSError,subprocess.TimeoutExpired):return None
    def close(self):pass

class WindowsMedia:
    def __init__(self):
        import winrt.runtime as runtime
        import winrt.windows.media.control as control
        self.runtime=runtime;self.control=control
        runtime.init_apartment(runtime.ApartmentType.MULTI_THREADED)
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
                return Track(clean(props.title),clean(props.artist),clean(session.source_app_user_model_id),
                             session.get_playback_info().playback_status==status.PLAYING)
        return None
    def get(self):return asyncio.run(asyncio.wait_for(self._read(),timeout=4))
    def close(self):self.runtime.uninit_apartment()

class NowPlaying:
    def __init__(self, factory=None, interval=1.5):
        self.factory=factory or (WindowsMedia if sys.platform=="win32" else LinuxMedia)
        self.interval=interval;self.halt=threading.Event();self.track=None;self.thread=None
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.halt.clear()
        self.thread=threading.Thread(target=self._poll,daemon=True,name="FuryRGB media session")
        self.thread.start()
    def _poll(self):
        provider=None
        try:
            provider=self.factory()
            while not self.halt.is_set():
                try:track=provider.get()
                except Exception:track=None
                if not self.halt.is_set():self.track=track
                self.halt.wait(self.interval)
        except Exception:pass
        finally:
            self.track=None
            if provider:
                try:provider.close()
                except Exception:pass
    def stop(self):
        self.halt.set();self.track=None
