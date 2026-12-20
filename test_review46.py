"""Offline regressions: no access to USB, audio, media, or systemd."""
import ast
import io
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import diagnostics as d
import furyrgb as f
import review_features as r
import song_colors as sc
from test_background import profile
from test_studio import Fake

def main():
    src=Path(f.__file__).read_text(encoding="utf-8")
    tree=ast.parse(src)
    studio=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="Studio")
    for method in ("run","hardware_permissions"):
        body=next(n for n in studio.body if isinstance(n,ast.FunctionDef) and n.name==method)
        assert "open_console" not in ast.unparse(body)
    assert 'if a.advanced:diag.enable(stdout=True)' in src
    assert 'set_option(CONFIG,"advanced",True)' not in src
    assert 'button(right,"Consola",lambda:diag.open_console(self.root)' in src
    # Exercise the real HID exchange/diagnostic path, simulating the fd and ACK.
    d.enable();d.clear()
    dev=f.HID();dev.fd=99;dev._firmware_report=f.hw.Report("custom");dev._custom_owned=True
    with patch.object(f.os,"write",return_value=65) as write,patch.object(f.select,"select",return_value=([99],[],[])),patch.object(f.os,"read",return_value=f.MAGIC+b"\x00\x00\x13\x74"+bytes(56)):
        dev.release_custom();assert write.call_args.args[1][:6]==b"\0"+f.MAGIC+b"\x04"
        assert not dev._custom_owned
    assert "86 54 53 02 04" in d.snapshot()
    assert d.statistics()[0]["86 / 04"]==1
    k=Fake();k.active=True;k.restore_native()
    assert k.commands[-1]==f.MAGIC+b"\x04" and not k.active
    # Manual delay: no premature audio activity.
    offset=r.AudioOffset()
    assert offset.apply((1,0,0),1,100)==(0,0,0)
    assert offset.apply((0,1,0),1.05,100)==(0,0,0)
    assert offset.apply((0,0,1),1.11,100)==(1,0,0)
    assert offset.apply((0,0,1),1.12,0)==(0,0,1)
    # No art network/provider when disabled; fallback and dark/gray rejection.
    from PIL import Image
    buf=io.BytesIO();Image.new("RGB",(12,12),(100,100,100)).save(buf,"PNG")
    assert sc.extract_palette(buf.getvalue()) is None
    s=sc.SongPalette(lambda: (_ for _ in ()).throw(AssertionError("provider started")),artwork_enabled=False)
    s.configure("Portada del álbum");assert s.thread is None
    assert s.colors((1,0,0),f.AUDIO_DEFAULTS)==tuple(f.AUDIO_DEFAULTS)
    # Test time-based transition, including convergence at high FPS.
    s.cover=("#ff0000",)*4
    with patch.object(sc.time,"monotonic",return_value=10):s.colors((1,0,0),f.AUDIO_DEFAULTS)
    with patch.object(sc.time,"monotonic",return_value=10.25):c=s.colors((1,0,0),f.AUDIO_DEFAULTS)
    assert c!=("#ff0000",)*4 and c!=tuple(f.AUDIO_DEFAULTS)
    for n in range(1,601):
        with patch.object(sc.time,"monotonic",return_value=10.25+n/120):c=s.colors((1,0,0),f.AUDIO_DEFAULTS)
    assert c==("#ff0000",)*4
    s.stop()
    # Strict JSON and no personal USB descriptors in report.
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"profile.json";p.write_text(json.dumps(profile()));assert f.validate_music_profile(r.read_profile(p))
        for data in ('{"map":[],"map":[]}', '{"x":NaN}', ' '*65537, '[]'):
            p.write_text(data)
            try:r.read_profile(p)
            except ValueError:pass
            else:raise AssertionError("invalid JSON accepted")
    for key,value in [("map",[False]+f.DEFAULT_MAP[1:]),("colors",["#12  34"]*61),("fnf_keys",[1,2,3,61]),("fnf_offset",251),("media_read","true"),("unexpected",1)]:
        obj=profile();obj[key]=value
        try:f.validate_music_profile(obj)
        except (ValueError,TypeError):pass
        else:raise AssertionError(key)
    def run(args,**kw):
        if "-v" in args:return NS(returncode=0,stdout="Bus 001 Device 012: ID 0603:0061\n iSerial 3 PRIVATE\n idVendor 0x0603 Name\n idProduct 0x0061 Name\n bInterval 1\n /home/private")
        return NS(returncode=0,stdout="Bus 000 Device 010: ID 342d:dfa3 SECRET")
    report=r.compatibility_report("custom",run,"linux")
    assert "PRIVATE" not in report and "SECRET" not in report and "/home" not in report and "Bus 001" not in report
    assert "idVendor 0x0603" in report and "NOT READ" in report and "Present now" in report
    assert r.service_command(["python","app.py"])==["systemd-run","--user","--unit=furyts61-uno-music","--collect","python","app.py","music-session"]
    assert "--enable" not in r.service_command(["python"])
    print("PASS: console opt-in, real transport mock exit trace, manual audio delay, cover transitions, strict JSON, private compatibility report, transient service arguments.")

if __name__=="__main__":main()
