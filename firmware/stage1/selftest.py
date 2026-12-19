#!/usr/bin/env python3
"""Executes the stage-1 Thumb probe and native RGB buffer writer in Unicorn.
The native dispatcher and peripheral trigger are intercepted, not simulated."""
import argparse
from pathlib import Path
from unicorn import *
from unicorn.arm_const import *
from stage1 import build, BASE
from firmware_lab import crc

def test(original):
    image=build(original)
    assert crc(image)==0x179e2777
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(BASE,0x8000); u.mem_write(BASE,image); u.mem_protect(BASE,0x8000,UC_PROT_READ|UC_PROT_EXEC)
    RAM=0x20000000;u.mem_map(RAM,0x1000)
    IN=RAM+0x491;OUT=RAM+0x451;RGB=RAM+0x55c
    SP=RAM+0xbc0; CALL=BASE+0x522c
    calls={"native":0,"commit":0}
    def hook(u,addr,size,x):
        if addr==0x08004ff4:
            calls["native"]+=1
            assert u.reg_read(UC_ARM_REG_R0)==IN and u.reg_read(UC_ARM_REG_R1)==OUT
            assert u.reg_read(UC_ARM_REG_SP)==SP
            u.mem_write(OUT,b"\xff\xff");u.reg_write(UC_ARM_REG_R0,0)
        elif addr==0x08000758:
            calls["commit"]+=1
            assert u.reg_read(UC_ARM_REG_R1)==2 and u.reg_read(UC_ARM_REG_R2)==1
        else: return
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE,hook)
    def request(req):
        u.mem_write(IN,req.ljust(64,b"\0"));u.mem_write(OUT,bytes(64))
        u.reg_write(UC_ARM_REG_R0,IN);u.reg_write(UC_ARM_REG_R1,OUT);u.reg_write(UC_ARM_REG_SP,SP)
        u.emu_start(CALL|1,CALL+4,count=20000)
        assert u.reg_read(UC_ARM_REG_PC)==CALL+4 and u.reg_read(UC_ARM_REG_SP)==SP
        return bytes(u.mem_read(OUT,64))
    for p in [b"\x85\x01",b"\x0b",b"\x86TS\x02",b"\x86US\x03"]:
        assert request(p)[:2]==b"\xff\xff"
    assert calls["native"]==4
    h=b"\x86TS\x03"
    assert request(h+b"\0")[:7]==h+bytes([0,116,32])
    assert calls["commit"]==0
    assert request(h+bytes([1,0,8,16,32]))[4]==0
    assert bytes(u.mem_read(RGB,3))==bytes([8,16,32])
    assert request(h+bytes([1,115,1,2,3]))[4]==0
    assert bytes(u.mem_read(RGB+345,3))==bytes([1,2,3])
    for payload in [bytes([1,116,1,2,3]),bytes([1,0,33,0,0]),bytes([1,0,0,33,0]),bytes([1,0,0,0,33])]:
        assert request(h+payload)[4]==2
    assert request(h+bytes([0xff]))[4]==1
    assert calls["commit"]==2
    print("PASS: native pass-through, unchanged stack, RGB buffer writes, limits.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("original",type=Path)
    test(p.parse_args().original.read_bytes())
