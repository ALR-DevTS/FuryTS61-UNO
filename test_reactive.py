"""Offline tests for new lighting modes. No real keyboard or media session."""
import io
import base64
import array
import math
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
from PIL import Image
import furyrgb as f
import reactive as r
import song_colors as sc
from windows_reactive import target_device

BLACK=["#000000"]*61

def test_reactive():
    engine=r.Reactive(f.GEO,[k[2] for k in f.KEYS]);index=r.CODE_TO_INDEX[17] # W
    assert f.KEYS[index][2]=="W"
    engine.press(index,1);engine.press(index,1.01)
    assert len(engine.events)==1
    for style in r.GAME_STYLES:
        values=engine.render(1.08,style,"#ff0000","#0000ff",.6,BLACK)
        assert len(values)==61
        assert any(v!="#000000" for v in values),style
        assert len(f.frame_for(f.DEFAULT_MAP,values,100))==348
    flash=engine.render(1,"Destello","#ff0000","#0000ff",.6,BLACK)
    assert flash[index]=="#ff0000" and sum(v!="#000000" for v in flash)==1
    assert engine.render(2,"Destello","#ff0000","#0000ff",.6,BLACK)==BLACK
    assert not engine.events
    assert len(r.CODE_TO_INDEX)==61 and r.windows_key_index(0x1d,2)==60
    assert r.windows_key_index(0x1d,0)==53 and r.windows_key_index(0x38,2)==57
    assert r.windows_key_index(0x5b,2)==54 and r.windows_key_index(0x1d,4) is None
    assert target_device(r"\\?\HID#VID_0603&PID_0061&MI_00#abc")
    assert not target_device(r"\\?\HID#VID_0603&PID_0062&MI_00#abc")
    assert not target_device(r"\\?\HID#VID_0603&PID_00610&MI_00#abc")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for name,vid,pid,bits in (
            ("event0","0603","0061",(1<<30)|(1<<57)),
            ("event1","0603","0062",(1<<30)|(1<<57)),
            ("event2","0603","0061",1<<30),
            ("event3","1234","0061",(1<<30)|(1<<57))):
            dev=root/name/"device"
            (dev/"id").mkdir(parents=True);(dev/"capabilities").mkdir()
            (dev/"id/vendor").write_text(vid);(dev/"id/product").write_text(pid)
            (dev/"capabilities/key").write_text(format(bits,"x"))
        assert r.linux_keyboard_paths(root,root)==[root/"event0"]

def test_fnf():
    engine=r.Reactive(f.GEO,[k[2] for k in f.KEYS])
    indices=[r.CODE_TO_INDEX[i] for i in (30,31,37,38)] # A/S/K/L
    colors=["#ff0000","#00ff00","#0000ff","#ffff00"]
    args=(1,"FNF gamer","#ffffff","#ffffff",.6,BLACK)
    opts=dict(fnf_keys=indices,fnf_colors=colors,fnf_idle=0)
    assert engine.render(*args,**opts)==BLACK
    engine.press(r.CODE_TO_INDEX[17],1)
    assert engine.render(*args,**opts)==BLACK
    engine.press(indices[0],1);engine.press(indices[2],1)
    frame=engine.render(*args,**opts)
    assert frame[indices[0]]==colors[0] and frame[indices[2]]==colors[2]
    assert sum(v!="#000000" for v in frame)==2
    automatic=["#00ffff"]*4
    frame=engine.render(*args,**opts,auto_palette=automatic)
    assert frame[indices[0]]==automatic[0] and frame[indices[2]]==automatic[2]
    for style in r.FNF_STYLES:
        frame=engine.render(1.1,style,"#ffffff","#ffffff",.6,BLACK,**opts)
        assert len(frame)==61 and frame!=BLACK,style
    engine=r.Reactive(f.GEO,[k[2] for k in f.KEYS])
    frame=engine.render(*args,fnf_keys=indices,fnf_colors=colors,fnf_idle=50)
    assert frame[indices[0]]=="#800000" and frame[indices[1]]=="#008000"
    musical=engine.render(1,"FNF musical","#fff000","#fff000",.6,BLACK,**opts,levels=(1,.5,.1))
    assert musical[indices[0]]!="#000000"
    assert engine.render(*args,**opts)==BLACK

def test_palette():
    cover=Image.new("RGB",(100,100))
    cover.paste((255,0,0),(0,0,55,100))
    cover.paste((0,0,255),(55,0,100,100))
    data=io.BytesIO();cover.save(data,"PNG");data=data.getvalue()
    palette=sc.extract_palette(data)
    assert len(palette)==4 and "#ff0000" in palette and "#0000ff" in palette
    assert sc.extract_palette(b"")==None
    assert sc.artwork_bytes("data:image/png;base64,"+base64.b64encode(data).decode())==data
    assert sc.artwork_bytes("data:image/png;base64,%%%%")==None
    assert sc.energy_palette_levels((0,0,0),(1,1,1))==(0,0,0)
    assert all(abs(a-b)<1e-9 for a,b in zip(sc.energy_palette_levels((.8,.08,.04),(1,1,1)),(1,.1,.05)))
    from windows_backend import WindowsLevels
    def band(freq):
        analyzer=WindowsLevels(16000,1)
        analyzer.update(array.array("f",(.5*math.sin(2*math.pi*freq*i/16000) for i in range(1600))).tobytes())
        return analyzer.color_levels
    low,high=band(60),band(5000)
    assert low[0]>low[2] and high[2]>high[0],(low,high)
    assert sc.rhythmic_cover(palette,(0,0,0))==palette
    assert sc.rhythmic_cover(palette,(1,0,0))!=sc.rhythmic_cover(palette,(0,0,1))
    assert sc.artwork_bytes("http://localhost:1234/cover.png") is None
    assert sc.artwork_bytes("https://example.org/cover.png") is None
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"cover.png";path.write_bytes(data)
        if not f.WINDOWS:assert sc.artwork_bytes(path.as_uri())==data
    a=sc.spectrum_colors((1,.1,.1));b=sc.spectrum_colors((.1,.1,1))
    assert len(a)==4 and a!=b
    class Source:
        def get(self):return palette
        def close(self):pass
    song=sc.SongPalette(Source)
    assert song.colors((1,1,1),f.AUDIO_DEFAULTS)==f.AUDIO_DEFAULTS
    song.configure("Portada del álbum")
    deadline=time.monotonic()+1
    while song.cover is None and time.monotonic()<deadline:time.sleep(.01)
    assert song.colors((1,.5,.2),f.AUDIO_DEFAULTS)==palette
    assert song.origin=="Portada del álbum"
    song.configure("Portada + ritmo")
    deadline=time.monotonic()+1
    while song.cover is None and time.monotonic()<deadline:time.sleep(.01)
    assert song.colors((0,0,1),f.AUDIO_DEFAULTS)==sc.rhythmic_cover(palette,(0,0,1))
    assert song.origin=="Portada + ritmo"
    song.configure("Espectro automático")
    assert song.colors((1,.1,.1),f.AUDIO_DEFAULTS)==a
    song.stop()
    song=sc.SongPalette(lambda: (_ for _ in ()).throw(ImportError()))
    song.configure("Portada del álbum")
    assert song.colors((1,.1,.1),f.AUDIO_DEFAULTS)==tuple(f.AUDIO_DEFAULTS)
    assert song.origin=="Manual"
    assert song.colors((0,0,0),f.AUDIO_DEFAULTS)==tuple(f.AUDIO_DEFAULTS)
    song.stop()
    for name in f.STYLES:
        frame=f.audio_palette((.7,.8,1),name,("#ff0000",)*4,now=1.1,use_palette=True)
        assert len(frame)==61
        assert all(f.color(x)[1:]==(0,0) for x in frame),name
    # Simulate WinRT's current media session and byte-array thumbnail.
    class Stream:
        size=len(data)
        def get_input_stream_at(self,i):assert i==0;return self
        def close(self):pass
    class Thumb:
        async def open_read_async(self):return Stream()
    class Reader:
        def __init__(self,s):assert s.size==len(data)
        async def load_async(self,n):return n
        def read_bytes(self,arr):arr[:]=data
        def close(self):pass
    class Session:
        source_app_user_model_id="mock.player"
        def get_playback_info(self):return NS(playback_status=1)
        async def try_get_media_properties_async(self):return NS(title="test",artist="test",album_title="test",thumbnail=Thumb())
    class Manager:
        @classmethod
        async def request_async(cls):return cls()
        def get_current_session(self):return Session()
    win=sc.WindowsArtwork.__new__(sc.WindowsArtwork);win.key=None;win.palette=None
    win.control=NS(GlobalSystemMediaTransportControlsSessionManager=Manager,GlobalSystemMediaTransportControlsSessionPlaybackStatus=NS(PLAYING=1))
    win.streams=NS(DataReader=Reader)
    assert win.get()==palette and win.get()==palette
    # Track artwork is parsed from a playing MPRIS session, not unrelated players.
    provider=sc.LinuxArtwork()
    with patch.object(sc.shutil,"which",return_value="playerctl"),patch.object(sc,"_command",return_value="Paused\tfile:///ignored.png\nPlaying\tfile:///cover.png"),patch.object(sc,"artwork_bytes",return_value=data) as get:
        assert provider.get()==palette and provider.get()==palette
        get.assert_called_once_with("file:///cover.png")

def test_profile():
    cfg=dict(map=f.DEFAULT_MAP,colors=BLACK,brightness=50)
    v=f.validate_music_profile(cfg)
    assert v["audio_source"]=="Manual" and v["game_style"]==r.GAME_STYLES[0]
    cfg.update(audio_source="Portada del álbum",game_style="Onda expansiva",game_duration=850,game_ambient=15)
    v=f.validate_music_profile(cfg)
    assert v["audio_source"]=="Portada del álbum" and v["game_duration"]==850
    assert v["fnf_keys"]==list(r.FNF_KEYS)
    cfg.update(fnf_keys=[0,1,2,3],fnf_colors=["#112233"]*4,fnf_idle=7,game_source="Portada + ritmo")
    v=f.validate_music_profile(cfg)
    assert v["fnf_keys"]==[0,1,2,3] and v["fnf_idle"]==7 and v["game_source"]=="Portada + ritmo"
    for key,value in (("fnf_keys",[0,0,1,2]),("fnf_keys",[0,1,2,58]),("fnf_keys",[True,1,2,3]),("fnf_colors",["#badbad"]*3),("fnf_idle",101),("game_source","bad"),("game_style","bad"),("audio_source","bad"),("game_duration",0),("game_ambient",101),("game_colors",["#xyzxyz"]*2)):
        invalid=dict(cfg);invalid[key]=value
        try:f.validate_music_profile(invalid)
        except (ValueError,TypeError):pass
        else:raise AssertionError(key)

if __name__=="__main__":
    test_reactive();test_fnf();test_palette();test_profile()
    print("PASS: 28 reactive styles, FNF custom lane colors/mapping, audio spectrum and hybrid palette, device-specific key indices, cover extraction, fallback, all 86 music styles, settings migration.")
