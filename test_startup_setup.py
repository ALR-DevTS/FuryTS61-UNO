"""Offline tests of initial setup, transparent product assets and presence."""
import json
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
import startup_setup as s
import furyrgb as f
from PIL import Image

def main():
    with tempfile.TemporaryDirectory() as d:
        config=Path(d)/"studio.json"
        assert not s.complete(config) and s.appearance(config)=="Blanco"
        existing={"map":f.DEFAULT_MAP.copy(),"colors":["#123456"]*61,"brightness":45,"macro_sequence":"A, D"}
        config.write_text(json.dumps(existing))
        s.save_setup(config,"es",f.DEFAULT_THEME,"Negro",f.THEMES,f.THEME_REVISION)
        assert s.complete(config) and s.appearance(config)=="Negro"
        result=json.loads(config.read_text())
        for key,val in existing.items():assert result[key]==val
        assert result["language"]=="es" and result["theme"]==f.DEFAULT_THEME
        s.set_keyboard_color(config,"Blanco")
        assert s.complete(config) and s.appearance(config)=="Blanco"
        s.reset(config)
        assert not s.complete(config) and s.appearance(config)=="Blanco"
        assert json.loads(config.read_text())==result
        try:s.save_setup(config,"bad",f.DEFAULT_THEME,"Negro",f.THEMES,f.THEME_REVISION)
        except ValueError:pass
        else:raise AssertionError("Invalid language accepted")
        assert not s.complete(config)
        s.state_path(config).write_text('{"completed":true,"notice_version":true,"keyboard_color":"invalid"}')
        assert not s.complete(config) and s.appearance(config)=="Blanco"
        usb=Path(d)/"usb";usb.mkdir()
        assert s.device_present("linux",usb) is False
        dev=usb/"1-1";dev.mkdir()
        (dev/"idVendor").write_text("0603\n");(dev/"idProduct").write_text("0061\n")
        assert s.device_present("linux",usb) is True
        (dev/"idProduct").write_text("dfa3")
        assert s.device_present("linux",usb) is False
        hid=SimpleNamespace(enumerate=lambda v,p:[dict(vendor_id=0x0603,product_id=0x61)])
        assert s.device_present("win32",hid_module=hid) is True
        hid.enumerate=lambda v,p:[]
        assert s.device_present("win32",hid_module=hid) is False
    for variant,file in s.PRODUCT_FILES.items():
        with Image.open(f.ASSETS/file) as i:
            assert i.mode=="RGBA" and i.getchannel("A").getextrema()==(0,255)
            assert i.getpixel((0,0))[3]==0
        im=s.product_image(f.ASSETS,variant)
        assert im.width>im.height*2
    monitor=s.Presence(lambda:True,.01);monitor.start()
    end=time.monotonic()+1
    while monitor.value is None and time.monotonic()<end:time.sleep(.01)
    assert monitor.value is True
    monitor.stop();monitor.thread.join(1)
    assert not monitor.thread.is_alive()
    print("PASS: initial setup, notice acceptance, reset without profile loss, variant PNGs, Linux/Windows USB presence.")

if __name__=="__main__":main()
