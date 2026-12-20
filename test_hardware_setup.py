import tempfile
from pathlib import Path
import hardware_setup as h
import startup_setup as setup
import furyrgb as f
import diagnostics as d
from test_studio import Fake

class Stock(f.HID):
    def __init__(self):self.commands=[]
    def exchange(self,body,expected):
        self.commands.append(body)
        if body[:2]==b"\x85\x01":return b"\x85\x01\x01\x05"+bytes(60)
        if body[:2]==b"\x85\x03":return b"\x85\x03\x02"+bytes(61)
        if body==f.MAGIC+b"\0":raise RuntimeError("Unsupported")
        raise AssertionError("Unexpected mutation")
class Broken(Stock):
    def exchange(self,body,expected):self.commands.append(body);raise RuntimeError("No native response")

def main():
    k=Fake();r=k.probe_firmware();assert r.custom and r.native and not r.active
    assert k.commands==[b"\x85\x01\0",f.MAGIC+b"\0"]
    k=Stock();r=k.probe_firmware();assert r.native and not r.custom
    try:k.send_frame(bytes(348))
    except RuntimeError:pass
    else:raise AssertionError("Custom frame on stock")
    k.native_effect(2)
    assert k.commands==[b"\x85\x01\0",f.MAGIC+b"\0",b"\x85\x03\x02"]
    k=Broken();assert k.probe_firmware().mode=="unknown";assert len(k.commands)==1
    assert "event*" not in f.UDEV and "event*" in h.UDEV_GAMER
    assert h.commands(False,False)=="" and "71-furyts61" not in h.commands(True,False)
    assert "71-furyts61" in h.commands(False,True)
    original=f.DEFAULT_MAP.copy();g=h.Calibration(original)
    g.confirm(original[1]);assert g.mapping[0]==original[1] and g.mapping[1]==original[0]
    try:g.confirm(original[1])
    except ValueError:pass
    else:raise AssertionError("Duplicate calibration accepted")
    while not g.done:g.confirm(g.candidate)
    assert len(set(g.mapping))==61 and original==f.DEFAULT_MAP
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/"profile.json";assert not setup.option(p,"gamer_allowed")
        setup.save_setup(p,"en",f.DEFAULT_THEME,"Blanco",f.THEMES,f.THEME_REVISION,gamer_allowed=True)
        assert setup.option(p,"gamer_allowed")
        setup.set_option(p,"gamer_allowed",False);assert not setup.option(p,"gamer_allowed")
    d.enable();d.clear()
    for _ in range(700):d.hid_tx(f.MAGIC+b"\x02\x00\x02"+b"SECRET")
    assert len(d.snapshot().splitlines())==600 and "SECRET" not in d.snapshot()
    print("PASS: native-first detection, stock write protection, optional permissions, unique confirmed map, bounded diagnostics.")

if __name__=="__main__":main()
