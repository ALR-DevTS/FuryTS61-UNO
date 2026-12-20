"""Offline process-handoff tests. No device, audio server, graphical display or firmware."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch
from contextlib import contextmanager
import furyrgb as f

def profile():
    return dict(map=f.DEFAULT_MAP.copy(), colors=["#102030"]*61,
                brightness=40, audio_fps=60, audio_style="Espectro",
                audio_colors=list(f.AUDIO_DEFAULTS), sensitivity=120, speed=90,
                auto_cycle=False, cycle_secs=30, background_audio=True)

class FakeMonitor:
    def __init__(self,directory,fail=False):
        self.directory=directory;self.error=None;self.n=0;self.fail=fail
    @property
    def levels(self):
        self.n+=1
        return (self.n%10/10,.7,.4)
    def start(self):
        if self.fail:raise RuntimeError("simulated audio failure")
        (self.directory/"audio-started").touch()
    def stop(self):
        (self.directory/"audio-stopped").touch()

class FakeLink:
    def __init__(self,directory):self.directory=directory;self.previous=None
    def run(self,fn):return fn(self)
    def send_frame(self,frame,previous=None):
        assert len(frame)==f.SLOTS*3
        assert previous==self.previous
        with (self.directory/"frames.log").open("a") as file:
            file.write(frame.hex()+"\n")
        self.previous=frame
    def close(self):(self.directory/"hid-closed").touch()

class FakeKeys:
    def __init__(self,directory,fail=False):
        self.directory=directory;self.fail=fail;self.error=None;self.n=0
    def start(self):
        if self.fail:raise RuntimeError("simulated input failure")
        (self.directory/"keys-started").touch()
    def drain(self):
        self.n+=1
        return [(31+int(self.n%2),time.monotonic())] if self.n%5==0 else []
    def stop(self):(self.directory/"keys-stopped").touch()

def child(fd,token,fail=False):
    lease=f.PlaybackLease()
    if f.WINDOWS:
        assert lease.wait_for_lease(10,handoff=True)
    else:lease.adopt(fd)
    try:
        state=lease.read()
        mode=state.get("mode","music")
        return f.background_loop(lease,token,state["profile"],FakeMonitor(lease.directory,fail),
                                 FakeLink(lease.directory),threading.Event(),mode=mode,
                                 key_input=FakeKeys(lease.directory,fail) if mode=="gamer" else None)
    finally:lease.close()

def launch_fake(lease,settings,fail=False,mode="music"):
    original=subprocess.Popen
    children=[]
    def spawn(args,**kwargs):
        proc=original([sys.executable,str(Path(__file__).resolve()),"child",args[-3] if not f.WINDOWS else "-1",args[-1],str(int(fail))],**kwargs)
        children.append(proc)
        return proc
    try:
        with patch.object(f.subprocess,"Popen",side_effect=spawn),patch.object(f.os,"geteuid",return_value=1000,create=True):
            f.launch_background(lease,settings,mode=mode)
        return children[0]
    except BaseException:
        for proc in children:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=10)
        raise

def wait_for_frames(directory,minimum=4):
    end=time.monotonic()+4
    while time.monotonic()<end:
        try:
            frames=(directory/"frames.log").read_text().splitlines()
            if len(frames)>=minimum:return frames
        except FileNotFoundError:pass
        time.sleep(.03)
    raise AssertionError("Background frames did not continue")

@contextmanager
def isolated_runtime(root):
    with patch.dict(os.environ,{"XDG_RUNTIME_DIR":str(root),"LOCALAPPDATA":str(root)}),patch.object(f,"CONFIG",root/"FuryRGB"/"studio.json"):
        yield

def test_handoff(root):
    with isolated_runtime(root):
        lease=f.PlaybackLease();assert f.enter_gui(lease) is None
        cfg=profile()
        proc=launch_fake(lease,cfg)
        try:
            lease.close() # Window/parent closes; child has inherited the lock.
            initial=wait_for_frames(lease.directory)
            time.sleep(.18)
            assert len(wait_for_frames(lease.directory))>len(initial)
            contender=f.PlaybackLease()
            assert not contender.acquire()
            token=lease.read()["token"]
            assert f.background_command("music-status")==0
            # Test that reopening the GUI requests handback instead of racing USB writes.
            resumed=f.enter_gui(contender)
            assert resumed==f.validate_music_profile(cfg)
            assert proc.wait(timeout=5)==0
            assert (lease.directory/"audio-stopped").exists()
            assert (lease.directory/"hid-closed").exists()
            assert not lease.stop_path(token).exists()
            assert lease.read()["role"]=="gui"
            contender.close()
        finally:
            if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
            lease.close()

def test_stop(root):
    with isolated_runtime(root):
        lease=f.PlaybackLease();assert f.enter_gui(lease) is None
        cfg=profile()
        proc=launch_fake(lease,cfg)
        try:
            lease.close()
            wait_for_frames(lease.directory)
            assert f.background_command("music-stop")==0
            assert proc.wait(timeout=5)==0
            state=lease.read()
            assert state["role"]=="stopped" and state["reason"]=="stop"
            expected=f.frame_for(cfg["map"],cfg["colors"],cfg["brightness"]).hex()
            assert (lease.directory/"frames.log").read_text().splitlines()[-1]==expected
            assert lease.acquire()
            lease.close()
        finally:
            if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
            lease.close()

def test_failure(root):
    with isolated_runtime(root):
        lease=f.PlaybackLease();assert f.enter_gui(lease) is None
        try:
            try:launch_fake(lease,profile(),fail=True)
            except RuntimeError as exc:assert "simulated audio failure" in str(exc)
            else:raise AssertionError("Worker failure was not reported")
            assert lease.read()["role"]=="gui"
            other=f.PlaybackLease();assert not other.acquire()
        finally:lease.close()
        assert other.acquire();other.close()

def test_gamer(root):
    with isolated_runtime(root):
        lease=f.PlaybackLease();assert f.enter_gui(lease) is None
        cfg=profile();cfg.update(game_style="FNF gamer",fnf_idle=0,game_source="Manual",background_game=True)
        proc=launch_fake(lease,cfg,mode="gamer")
        try:
            lease.close()
            frames=wait_for_frames(lease.directory)
            time.sleep(.15)
            assert len(wait_for_frames(lease.directory))>len(frames)
            assert (lease.directory/"keys-started").exists() and not (lease.directory/"audio-started").exists()
            assert lease.read()["mode"]=="gamer"
            assert f.background_command("playback-status")==0
            contender=f.PlaybackLease();assert not contender.acquire()
            resumed=f.enter_gui(contender)
            assert resumed["resume_mode"]=="gamer" and resumed["game_style"]=="FNF gamer" and resumed["fnf_idle"]==0
            assert proc.wait(timeout=5)==0 and (lease.directory/"keys-stopped").exists()
            contender.close()
            assert lease.acquire()
            proc=launch_fake(lease,cfg,mode="gamer")
            lease.close()
            assert f.background_command("playback-stop")==0 and proc.wait(timeout=5)==0
            assert (lease.directory/"frames.log").read_text().splitlines()[-1]==f.frame_for(cfg["map"],cfg["colors"],cfg["brightness"]).hex()
        finally:
            if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
            lease.close()

def test_gamer_failure(root):
    with isolated_runtime(root):
        lease=f.PlaybackLease();assert f.enter_gui(lease) is None
        try:
            try:launch_fake(lease,profile(),fail=True,mode="gamer")
            except RuntimeError as exc:assert "simulated input failure" in str(exc)
            else:raise AssertionError("input startup failure ignored")
            assert lease.read()["role"]=="gui" and lease.fd is not None
        finally:lease.close()

def test_validation():
    cfg=profile();del cfg["background_audio"]
    assert f.validate_music_profile(cfg)["background_audio"] is True
    assert f.validate_music_profile(cfg)["background_game"] is True
    cfg["background_audio"]=False
    assert f.validate_music_profile(cfg)["background_audio"] is False
    for key,value in [("audio_fps",999),("audio_style","unknown"),("brightness",-1),
                      ("background_audio","yes"),("background_game","yes"),("map",[0]*61)]:
        invalid=profile();invalid[key]=value
        try:f.validate_music_profile(invalid)
        except (ValueError,TypeError):pass
        else:raise AssertionError(key)

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="child":
        sys.exit(child(int(sys.argv[2]),sys.argv[3],bool(int(sys.argv[4]))))
    test_validation()
    for test in (test_handoff,test_stop,test_failure,test_gamer,test_gamer_failure):
        with tempfile.TemporaryDirectory() as root:test(Path(root))
    print("PASS: detached Music/Gaming frames, exclusive HID lease, GUI handback, stop/restore, startup failure and profile migration.")
