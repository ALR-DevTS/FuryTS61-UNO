"""Offline tests for Windows HIDAPI and WASAPI adapters (no hardware/dependencies)."""
import array
import math
import time
import furyrgb as f
from windows_backend import WindowsHIDTransport, WindowsAudioMonitor, WindowsLevels, vendor_interfaces

GOOD={"vendor_id":0x0603,"product_id":0x0061,"usage_page":0xff00,
      "usage":1,"interface_number":2,"path":b"vendor"}
KEYBOARD={**GOOD,"usage_page":1,"usage":6,"interface_number":0,"path":b"keyboard"}
MOUSE={**GOOD,"usage_page":1,"usage":2,"interface_number":1,"path":b"mouse"}
DFU={**GOOD,"vendor_id":0x342d,"product_id":0xdfa3,"path":b"dfu"}

class FakeDevice:
    def __init__(self):
        self.opened=False;self.closed=False;self.packets=[];self.response=b""
        self.active=False;self.buffer=bytearray(348);self.committed=None
        self.bad=None
    def open_path(self,path):assert path==GOOD["path"];self.opened=True
    def set_nonblocking(self,flag):assert flag==1;return 0
    def close(self):self.closed=True
    def read(self,n,timeout):
        assert n==65
        if timeout==0:return []
        data,self.response=self.response,b""
        return list(self.bad if self.bad is not None else data)
    def write(self,packet):
        assert packet[0]==0 and len(packet)==65
        self.packets.append(packet)
        body=packet[1:]
        if body[:4] == f.MAGIC:
            op=body[4]
            assert op in (0,1,2,3,4)
            if op==1:self.active=True
            elif op==2:
                start,count=body[5:7]
                assert self.active and 1<=count<=19 and start+count<=116
                self.buffer[start*3:(start+count)*3]=body[7:7+count*3]
            elif op==3:self.committed=bytes(self.buffer)
            elif op==4:self.active=False
            data=f.MAGIC+bytes([0,int(self.active),19,116])+bytes(56)
        else:
            assert body[:2]==bytes([0x85,1])
            data=bytes([0x85,1,1,1])+bytes(60)
        self.response=(b"\x00" if len(self.packets)%2 else b"")+data
        return 65

class FakeHID:
    def __init__(self,infos):self.infos=infos;self.dev=FakeDevice();self.created=0
    def enumerate(self,vid,pid):
        assert (vid,pid)==(0x0603,0x0061)
        return self.infos
    def device(self):self.created+=1;return self.dev

class Bridge(WindowsHIDTransport,f.HID):pass

def expect_error(fn):
    try:fn()
    except (RuntimeError,ValueError,OSError):return
    raise AssertionError("Expected failure")

def test_hid():
    api=FakeHID([KEYBOARD,MOUSE,DFU,GOOD])
    assert vendor_interfaces(api)==[GOOD]
    assert vendor_interfaces(FakeHID([{**GOOD,"interface_number":-1}]))
    for infos in ([KEYBOARD,MOUSE,DFU],[GOOD,GOOD]):
        bad=FakeHID(infos)
        expect_error(lambda: Bridge(bad).__enter__())
        assert bad.created==0
    with Bridge(api) as dev:
        frame=f.frame_for(f.DEFAULT_MAP,["#aabbcc"]*61,50)
        dev.send_frame(frame)
        assert api.dev.committed==frame
        assert sum(p[1:5]==f.MAGIC and p[5]==2 for p in api.dev.packets)==7
        changed=bytearray(frame);changed[0]=1
        dev.send_frame(bytes(changed),frame)
        assert api.dev.committed==bytes(changed)
        dev.exit_custom()
        assert not api.dev.active
        before=len(api.dev.packets)
        expect_error(lambda:dev.custom(9))
        expect_error(lambda:dev.native(8,1))
        assert len(api.dev.packets)==before
        for bad in (b"",b"\xff"*64,b"\x86"*8):
            api.dev.bad=bad
            expect_error(lambda:dev.custom(0))
    assert api.dev.closed

class FakeStream:
    def __init__(self,callback):self.callback=callback;self.active=False;self.closed=False
    def is_active(self):return self.active
    def start_stream(self):self.active=True
    def stop_stream(self):self.active=False
    def close(self):self.closed=True

class FakeAudio:
    def __init__(self,loopback=True):
        self.info={"isLoopbackDevice":loopback,"maxInputChannels":2,"defaultSampleRate":48000,"index":9,"name":"Output loopback"}
        self.stream=None;self.terminated=False
    def get_default_wasapi_loopback(self):return self.info
    def open(self,**kw):
        assert kw["input"] and kw["input_device_index"]==9
        assert kw["rate"]==48000 and kw["channels"]==2
        assert kw["format"]==1 and not kw["start"]
        self.stream=FakeStream(kw["stream_callback"]);return self.stream
    def terminate(self):self.terminated=True

class FakePA:
    paFloat32=1;paComplete=2;paContinue=3;paAbort=4
    def __init__(self,loopback=True):self.audio=FakeAudio(loopback)
    def PyAudio(self):return self.audio

def test_audio():
    pa=FakePA();monitor=WindowsAudioMonitor(pa)
    assert monitor.start()=="Output loopback"
    tone=array.array("f",[.4*math.sin(2*math.pi*100*i/48000) for i in range(480) for _ in range(2)]).tobytes()
    assert pa.audio.stream.callback(tone,480,{},0)==(None,pa.paContinue)
    assert monitor.ready.is_set() and max(monitor.levels)>.1
    assert all(0<=v<=1 for v in monitor.levels)
    assert not monitor.error
    monitor.last_sample=time.monotonic()-1
    assert monitor.levels==(0,0,0)
    monitor.stop()
    assert pa.audio.stream.closed and pa.audio.terminated
    bad=FakePA(False)
    expect_error(WindowsAudioMonitor(bad).start)
    assert bad.audio.stream is None and bad.audio.terminated
    for rate in (16000,44100,48000,96000):
        levels=WindowsLevels(rate,2).update(tone)
        assert len(levels)==3 and all(0<=v<=1 for v in levels)

if __name__=="__main__":
    test_hid();test_audio()
    print("PASS: vendor-only HID enumeration, 64/65-byte reports, seven-block/per-key protocol, malformed replies, WASAPI loopback-only capture and cleanup.")
