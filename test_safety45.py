import json
import threading
import tempfile
from unittest.mock import Mock
from pathlib import Path
import diagnostics as d
import furyrgb as f
from test_studio import Fake

def main():
    assert len(f.LED_MATRIX)==5 and all(len(r)==14 for r in f.LED_MATRIX)
    assert sum(v==255 for r in f.LED_MATRIX for v in r)==9
    assert [v for r in f.LED_MATRIX for v in r if v!=255]==f.DEFAULT_MAP
    assert f.FPS_OPTIONS[-1]==120
    assert d.command_kind(f.MAGIC+bytes([2,115,1,1,2,3]))=="86 / 02"
    for body in (b"\x0b",b"\x85\x04\xff",f.MAGIC+b"\x02\x74\x01\0\0\0",f.MAGIC+b"\x02\x00\x00",f.MAGIC+b"\x03\xff"):
        try:d.hid_tx(body)
        except ValueError:pass
        else:raise AssertionError("HID guard allowed invalid packet")
    d.enable();d.clear();d.hid_tx(f.MAGIC+b"\x03")
    assert d.statistics()[0]["86 / 03"]==1 and d.statistics()[1]["86 / 03"]==1
    try:d.hid_tx(b"private")
    except ValueError:pass
    assert d.statistics()[0]["BLOCKED"]==1 and "private" not in d.snapshot()
    k=Fake();k.send_frame(bytes(348));assert k.active
    k.release_custom();k.release_custom()
    assert not k.active and sum(c==f.MAGIC+b"\x04" for c in k.commands)==1
    before=len(k.commands)
    try:k.custom(2,bytes([116,1,1,2,3]))
    except ValueError:pass
    assert len(k.commands)==before
    manifest=json.loads((Path(__file__).parent/"firmware/audit/hotfix-manifest.json").read_text())
    assert manifest["patched_sha256"]=="9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed"
    class MockLease:
        def write(self,state):self.state=dict(state)
        def requested(self,token):return None
    lease=MockLease();link=Mock()
    link.run.side_effect=lambda fn:fn(Mock(probe_firmware=lambda:f.hw.Report("custom")))
    state={"role":"background"}
    assert f.wait_music_reconnect(lease,"token",state,link,threading.Event(),presence=lambda:True)
    assert lease.state["role"]=="waiting-device" and state["role"]=="starting"
    link.close.assert_called_once()
    halt=threading.Event();halt.set()
    assert not f.wait_music_reconnect(lease,"token",state,link,halt,presence=lambda:False)
    link.run.side_effect=lambda fn:fn(Mock(probe_firmware=lambda:f.hw.Report("native")))
    try:f.wait_music_reconnect(lease,"token",state,link,threading.Event(),presence=lambda:True)
    except RuntimeError:pass
    else:raise AssertionError("Incompatible replug accepted")
    print("PASS: exact matrix, runtime HID allowlist, counters, malformed blocks rejected, native exit, hotfix manifest.")

if __name__=="__main__":main()
