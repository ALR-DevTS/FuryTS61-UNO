"""Offline sound generation, decoded files, consent/session lifecycle, mock mixer."""
import array
import hashlib
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from types import SimpleNamespace

import key_sounds as k
import i18n
import startup_setup
import furyrgb as f

class FakeSound:
    def __init__(self,buffer):self.pcm=buffer;self.volume=1
    def set_volume(self,value):self.volume=value
class FakeChannel:
    def __init__(self):self.plays=[]
    def play(self,sound):self.plays.append(sound)
class FakeMixer:
    def __init__(self):self.open=False;self.channel=FakeChannel();self.stopped=0;self.voices=0
    def init(self,**kwargs):self.open=True;self.config=kwargs
    def get_init(self):return (k.RATE,-16,1) if self.open else None
    def set_num_channels(self,count):self.voices=count
    def Sound(self,buffer):return FakeSound(buffer)
    def find_channel(self,force):assert not force;return self.channel
    def stop(self):self.stopped+=1
    def quit(self):self.open=False
class FakeInput:
    def __init__(self):self.started=0;self.stopped=0;self.error=None;self.events=[]
    def start(self):self.started+=1
    def stop(self):self.stopped+=1;self.events=[]
    def drain(self):events=self.events;self.events=[];return events

def main():
    signatures=set()
    for preset in k.PRESETS:
        sample=k.synthesize(preset);assert 0<len(sample)<=k.MAX_PCM_BYTES and len(sample)%2==0
        pcm=array.array("h");pcm.frombytes(sample);assert max(map(abs,pcm))<=12000
        signatures.add(hashlib.sha256(sample).hexdigest())
    assert len(signatures)==8
    now=[1.0];mixer=FakeMixer();player=k.Player(mixer=mixer,clock=lambda:now[0])
    assert not mixer.open
    reads=[]
    def reader():
        r=FakeInput();reads.append(r);return r
    session=k.Session(player,reader)
    session.poll();assert not reads
    session.start();assert reads[0].started==1 and mixer.open and mixer.voices==4
    assert mixer.config["buffer"]==256 and player.sound.volume==.08
    reads[0].events=[(1,0),(2,0),(3,0)]
    session.poll();assert len(mixer.channel.plays)==1 # bounded rapid presses
    now[0]+=.1;session.poll(shared=True);assert reads[0].stopped==1 and session.reader is None
    session.on_shared_press();assert len(mixer.channel.plays)==2
    player.set_volume(100);assert player.sound.volume==.4
    player.set_volume(0);now[0]+=.1;session.on_shared_press();assert len(mixer.channel.plays)==2
    player.set_volume(20);session.poll();assert len(reads)==2 and session.reader is reads[1]
    reads[1].error="disconnect"
    try:session.poll()
    except k.SoundError:pass
    else:raise AssertionError("Unplug did not stop sound session")
    assert not session.active and not mixer.open and reads[1].stopped==1
    session.start(demo=True);assert len(reads)==2
    session.stop();assert not mixer.open
    # Actual local FFmpeg conversion (when present); no audio hardware.
    decoded=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);wav=root/"tone.wav"
        with wave.open(str(wav),"wb") as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(k.RATE);out.writeframes(k.synthesize("Pop"))
        exe=shutil.which("ffmpeg")
        if exe:
            for ext,codec in [("wav",None),("mp3","libmp3lame"),("ogg","libvorbis"),("opus","libopus"),("flac","flac"),("aiff","pcm_s16be"),("m4a","aac"),("aac","aac"),("wma","wmav2"),("webm","libopus"),("caf","pcm_s16le"),("au","pcm_s16be")]:
                p=wav if ext=="wav" else root/("tone."+ext)
                if codec:
                    result=subprocess.run([exe,"-hide_banner","-loglevel","error","-y","-i",str(wav),"-c:a",codec,str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=12)
                    if result.returncode:continue # optional encoder not guaranteed on every CI host
                pcm=k.decode_local(p,ffmpeg=exe)
                assert 0<len(pcm)<=k.MAX_PCM_BYTES
                decoded.append(ext)
            assert "wav" in decoded
            # Longer local input is capped before mixing.
            long=root/"long.wav"
            with wave.open(str(long),"wb") as out:
                out.setnchannels(1);out.setsampwidth(2);out.setframerate(k.RATE);out.writeframes(bytes(k.RATE*2*5))
            assert len(k.decode_local(long,ffmpeg=exe))==k.MAX_PCM_BYTES
        # Local imports only; unsupported playlist, missing file, oversize.
        for path in [root/"x.m3u",root/"missing.mp3"]:
            try:k.decode_local(path,ffmpeg="")
            except k.SoundError:pass
            else:raise AssertionError("Unsupported input accepted")
        large=root/"large.wav"
        with large.open("wb") as out:out.truncate(k.MAX_FILE_BYTES+1)
        try:k.decode_local(large,ffmpeg="")
        except k.SoundError:pass
        else:raise AssertionError("Oversize accepted")
        # Verify real soundfile decoder in Windows CI (if installed).
        try:import soundfile
        except ImportError:pass
        else:
            assert len(k.decode_local(wav,ffmpeg=""))>0
            print("PASS: libsndfile real WAV decoder.")
    for lang in i18n.LANGUAGES:
        i18n.set_language(lang)
        risk=startup_setup.risk_text()
        assert "lsusb | grep 0603:0061" in risk and "FuryCube" in risk
        assert all(i18n.tr(x) in risk for x in startup_setup.RISK_BULLETS)
    assert f.VERSION=="4.7"
    print("PASS: eight distinct built-ins, capped mixer, opt-in/share/stop, local import validation, risk in all languages.")
    print("Actual FFmpeg formats decoded:",", ".join(decoded) or "not available")
if __name__=="__main__":main()
