#!/usr/bin/env python3
"""Offline tests. Requires unicorn. The native RGB writes are executed;
peripheral register operations, native dispatch/effects are intercepted.
This is not hardware or complete firmware emulation.
"""
import argparse
from pathlib import Path
import struct
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_EXEC
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from firmware_lab import BASE, APP, CFG, NEW_SP, build, crc, word
RAM=0x20000000
FLAG=RAM+0xbb8
CONFIG=RAM+0x118
PHASE=RAM+0x103
RGB=RAM+0x55c
IN=RAM+0x491
OUT=RAM+0x451
END=BASE+0x7f00
MAGIC=b"\x86TS\x02"

def selftest(original):
    image=build(original)
    assert len(image)==32768 and crc(image)==word(image, APP+0x20)
    assert image[:APP]==original[:APP] and image[CFG:]==original[CFG:]
    assert all(image[o]==original[o] for o in range(len(image))
               if not (APP<=o<APP+4 or APP+0x1c<=o<APP+0x24 or
                       0x4fd4<=o<0x4fd8 or 0x522c<=o<0x5230 or
                       0x6000<=o<0x6120 or 0x6200<=o<0x6234))
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(BASE,0x8000)
    u.mem_write(BASE,image)
    u.mem_protect(BASE,0x8000,UC_PROT_READ|UC_PROT_EXEC)
    u.mem_map(RAM,0x1000)
    u.mem_write(CONFIG,b"\x05\x22\x33\x44")
    u.mem_write(RGB,b"\xa5"*348)
    u.mem_write(PHASE,b"\x03")
    calls={"native":0,"render":0,"commit":0}
    writes=[]
    def hook(u,addr,size,userdata):
        if addr==0x08004ff4:
            calls["native"]+=1
            u.mem_write(OUT,b"\xff\xff")
        elif addr==0x080046a0:
            calls["render"]+=1
        elif addr==0x08000758:
            calls["commit"]+=1
            assert u.reg_read(UC_ARM_REG_R1)==2
            assert u.reg_read(UC_ARM_REG_R2)==1
        else:
            return
        u.reg_write(UC_ARM_REG_R0,0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    def on_write(u,access,addr,size,value,userdata):
        writes.append((addr,size))
    u.hook_add(UC_HOOK_CODE,hook)
    u.hook_add(UC_HOOK_MEM_WRITE,on_write)
    def execute(site):
        writes.clear()
        u.reg_write(UC_ARM_REG_SP,NEW_SP)
        u.reg_write(UC_ARM_REG_LR,END|1)
        u.reg_write(UC_ARM_REG_R0,IN)
        u.reg_write(UC_ARM_REG_R1,OUT)
        u.emu_start(site|1,site+4,count=200000)
        assert u.reg_read(UC_ARM_REG_PC)==site+4
        assert u.reg_read(UC_ARM_REG_SP)==NEW_SP
        for addr,size in writes:
            assert (OUT<=addr and addr+size<=OUT+64) or (RGB<=addr and addr+size<=RGB+348) or (FLAG<=addr and addr+size<=FLAG+8) or (addr==PHASE and size==1) or (RAM+0xa00<=addr and addr+size<=NEW_SP), (hex(addr),size)
    def command(op,extra=b"",status=0,active=None):
        req=MAGIC+bytes([op])+extra
        assert len(req)<=64
        u.mem_write(IN,req.ljust(64,b"\0"))
        u.mem_write(OUT,bytes(64))
        execute(BASE+0x522c)
        reply=bytes(u.mem_read(OUT,64))
        assert reply[:4]==MAGIC and reply[4]==status and reply[6:8]==bytes([19,116]) and reply[8:]==bytes(56),reply.hex()
        assert u.reg_read(UC_ARM_REG_R0)==0
        if active is not None: assert reply[5]==active, reply.hex()
    def native(packet):
        u.mem_write(IN,packet.ljust(64,b"\0"))
        u.mem_write(OUT,bytes(64))
        n=calls["native"]
        execute(BASE+0x522c)
        assert calls["native"]==n+1
    def render():
        execute(BASE+0x4fd4)
    command(0,active=0)
    command(2,bytes([0,1,255,0,0]),status=2,active=0)
    command(3,status=2,active=0)
    u.mem_write(CONFIG,bytes(4))
    command(1,status=2,active=0)
    u.mem_write(CONFIG,b"\x05\x22\x33\x44")
    command(1,active=1)
    assert u.mem_read(RGB,348)==bytes(348)
    assert calls["commit"]==0
    command(2,bytes([0,2,0x12,0x34,0x56,0x78,0x9a,0xbc]),active=1)
    assert u.mem_read(RGB,6)==bytes.fromhex("123456789abc")
    command(2,bytes([115,1,4,5,6]),active=1)
    assert u.mem_read(RGB+345,3)==bytes([4,5,6])
    command(2,bytes([30,19])+bytes(range(57)),active=1)
    assert u.mem_read(RGB+90,57)==bytes(range(57))
    before=bytes(u.mem_read(RGB,348))
    for start,count in [(116,1),(115,2),(0,0),(0,20),(255,1),(0,255)]:
        command(2,bytes([start,count]),status=3,active=1)
        assert u.mem_read(RGB,348)==before
    command(99,status=1,active=1)
    command(3,active=1)
    assert calls["commit"]==1
    render()
    assert calls["render"]==0
    native(b"\x85\x01")
    native(b"\x86TS\x01")
    command(0,active=1)
    native(b"\x85\x03\x01")
    command(0,active=0)
    assert u.mem_read(PHASE,1)==b"\0"
    render()
    assert calls["render"]==1
    command(1,active=1)
    u.mem_write(CONFIG,b"\x06\x22\x33\x44")
    render()
    assert calls["render"]==2
    command(0,active=0)
    command(1,active=1)
    u.mem_write(CONFIG,b"\x05\x22\x33\x44")
    command(2,bytes([0,1,1,2,3]),status=2,active=0)
    command(1,active=1)
    command(4,active=0)
    command(4,active=0)
    command(3,status=2,active=0)
    print("PASS: CRC, regiones preservadas, hooks BL, escrituras RGB originales,")
    print("      19 colores/paquete, índices límite, solicitudes inválidas,")
    print("      commit interceptado, cambio nativo y salida de modo personalizado.")
    print("NO TEST: luces físicas, funcionamiento completo, temporización, pila real, recuperación.")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("original",type=Path)
    selftest(ap.parse_args().original.read_bytes())
