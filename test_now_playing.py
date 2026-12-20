"""Offline metadata tests (no media access or audio)."""
import time
import io
from PIL import Image
from types import SimpleNamespace as NS
from unittest.mock import patch
import now_playing as m

def test_linux():
    rows="Paused\tvlc\tArtist A\tSong A\nPlaying\tspotify\tArtist B\tSong B\n"
    assert m.pick_linux(rows)==m.Track("Song B","Artist B","spotify",True)
    assert m.pick_linux(rows.splitlines()[0])==m.Track("Song A","Artist A","vlc",False)
    assert m.pick_linux("Stopped\tplayer\tArtist\tSong") is None
    assert m.pick_linux("Playing\tplayer\tArtist\t") is None
    with patch.object(m.shutil,"which",return_value="/usr/bin/playerctl"),patch.object(m.subprocess,"run",return_value=NS(stdout=rows,returncode=0)):
        assert m.LinuxMedia().get().title=="Song B"
    with patch.object(m.shutil,"which",return_value=None):assert m.LinuxMedia().get() is None

def test_windows():
    class Session:
        def __init__(self,title,status):
            self.title=title;self.status=status;self.source_app_user_model_id="test.player"
        def get_playback_info(self):return NS(playback_status=self.status)
        async def try_get_media_properties_async(self):return NS(title=self.title,artist="Artist")
    class Manager:
        @classmethod
        async def request_async(cls):return cls()
        def get_current_session(self):return Session("Paused",2)
        def get_sessions(self):return [Session("Playing",1)]
    w=m.WindowsMedia.__new__(m.WindowsMedia)
    w.control=NS(GlobalSystemMediaTransportControlsSessionManager=Manager,
                 GlobalSystemMediaTransportControlsSessionPlaybackStatus=NS(PLAYING=1,PAUSED=2))
    assert w.get()==m.Track("Playing","Artist","test.player",True)

def test_cover():
    out=io.BytesIO();Image.new("RGB",(300,240),(120,50,193)).save(out,"PNG");raw=out.getvalue()
    small=m.thumbnail_bytes(raw)
    with Image.open(io.BytesIO(small)) as im:
        assert max(im.size)<=120 and im.getpixel((0,0))==(120,50,193)
    assert not m.thumbnail_bytes(b"bad")
    rows="Playing\tspotify\tArtist\tOne\thttps://i.scdn.co/image/test\n"
    player=m.LinuxMedia()
    with patch.object(m.shutil,"which",return_value="/usr/bin/playerctl"),patch.object(m.subprocess,"run",return_value=NS(stdout=rows,returncode=0)) as run,patch.object(m,"artwork_bytes",return_value=raw) as fetch:
        track=player.get()
        assert track.artwork==small and track.art_url==""
        assert player.get().artwork==small
        fetch.assert_called_once()
        run.return_value=NS(stdout="Playing\tspotify\tArtist\tTwo\n",returncode=0)
        assert player.get().artwork is None
    class Reader:
        def __init__(self,stream):pass
        async def load_async(self,n):return n
        def read_bytes(self,b):b[:]=raw
        def close(self):pass
    class Stream:
        size=len(raw)
        def get_input_stream_at(self,n):return self
        def close(self):pass
    class Thumb:
        async def open_read_async(self):return Stream()
    import asyncio
    w=m.WindowsMedia.__new__(m.WindowsMedia);w.streams=NS(DataReader=Reader)
    assert asyncio.run(w._cover(NS(thumbnail=Thumb()),("track",)))==small
    assert asyncio.run(w._cover(NS(thumbnail=None),("other",))) is None

def test_lifecycle():
    class Provider:
        closed=False
        def get(self):return m.Track("Song","Artist","Test",True)
        def close(self):self.closed=True
    provider=Provider();poll=m.NowPlaying(lambda:provider,interval=.02);poll.start()
    end=time.monotonic()+1
    while poll.track is None and time.monotonic()<end:time.sleep(.01)
    assert poll.track and poll.track.title=="Song"
    poll.stop();poll.thread.join(1)
    assert poll.track is None and provider.closed

if __name__=="__main__":
    test_linux();test_windows();test_cover();test_lifecycle()
    print("PASS: local MPRIS / WinRT track selection, paused state, bounded cover images, polling and cleanup.")
