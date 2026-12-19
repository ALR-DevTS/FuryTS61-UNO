"""Protocol tests with a fake device; no USB access."""
import argparse,struct
from pathlib import Path
from flash_stage2 import *
class Sim:
    def __init__(self,data):self.mem=bytearray(data);self.buf=bytearray(PAGE);self.writes=[];self.fault=False
    def exchange(self,p,interrupt=False):
        op=p[0];r=bytearray(64);r[0]=op
        if op==0x71:
            a,n=struct.unpack_from("<IH",p,4);a-=BASE
            assert not interrupt
            r[2:2+n]=self.mem[a:a+n]
        elif op==0x5e:
            a,k=struct.unpack_from("<II",p,4);a-=BASE
            assert interrupt and k==1 and a in ALLOWED
            self.mem[a:a+PAGE]=b"\xff"*PAGE;self.writes.append(("erase",a))
            if self.fault:self.mem[0x5000]^=1
        elif op==0x63:
            a=struct.unpack_from("<H",p,2)[0];n=p[1]
            assert not interrupt
            self.buf[a:a+n]=p[4:4+n]
        elif op==0x65:
            a,n=struct.unpack_from("<IH",p,4);a-=BASE
            assert interrupt and n==PAGE and a in ALLOWED
            assert self.mem[a:a+PAGE]==b"\xff"*PAGE
            self.mem[a:a+PAGE]=self.buf;self.writes.append(("program",a))
        else:raise AssertionError(op)
        return bytes(r)
def main(original):
    stage2_build_stock=stage2_build(original)
    original=stage1_build(original);target=stage2_build_stock;fake=Sim(original)
    selective(fake,original,target,True,log=lambda *x:None)
    assert bytes(fake.mem)==target
    assert fake.writes==[(op,a) for a in ALLOWED for op in ("erase","program")]
    selective(fake,original,original,log=lambda *x:None)
    assert bytes(fake.mem)==original
    fake=Sim(original);fake.fault=True
    try:selective(fake,original,target,True,log=lambda *x:None)
    except RuntimeError:pass
    else:raise AssertionError("unexpected collateral erase accepted")
    assert fake.writes==[("erase",0x6200)]
    try:erase_packet(0)
    except ValueError:pass
    else:raise AssertionError("bootloader erase allowed")
    print("PASS: stage-2 install, restore, exact page order, protected region and abort on collateral erase (simulated).")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("original",type=Path)
    main(p.parse_args().original.read_bytes())
