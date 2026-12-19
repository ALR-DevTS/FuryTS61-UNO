#!/usr/bin/env python3
"""Experimental selective installer/restore: only the four RFG61 stage-2 pages.
Real flash writes ONLY with --install or --restore and explicit confirmation.
No automatic reboot. Recovery requires the device to remain accessible in DFU.
"""
import argparse
import struct
from pathlib import Path
from firmware_lab import validate, sha, BASE, APP, CFG, build as stage2_build
from stage1 import build as stage1_build, PAGE, pages
ALLOWED=(0x6200,0x6000,0x4e00,0x0200)
EXPECTED_INFO=bytes.fromhex("01 00 0d 04 b5 29 00 30 00 80 00 00 00 10 00 00")

def read_packet(offset,n):
    if not (0<=offset<32768 and 1<=n<=60 and offset+n<=32768):
        raise ValueError("Lectura fuera de flash")
    p=bytearray(64);p[0]=0x71
    struct.pack_into("<IH",p,4,BASE+offset,n)
    return bytes(p)

def erase_packet(offset):
    if offset not in ALLOWED: raise ValueError("Bloque no autorizado")
    p=bytearray(64);p[0]=0x5e
    struct.pack_into("<II",p,4,BASE+offset,1)
    return bytes(p)

def buffer_packet(offset,data):
    if not (0<=offset<PAGE and 1<=len(data)<=60 and offset+len(data)<=PAGE):
        raise ValueError("Búfer fuera de límites")
    p=bytearray(64);p[0]=0x63;p[1]=len(data)
    struct.pack_into("<H",p,2,offset);p[4:4+len(data)]=data
    return bytes(p)

def program_packet(offset):
    if offset not in ALLOWED: raise ValueError("Bloque no autorizado")
    p=bytearray(64);p[0]=0x65
    struct.pack_into("<IH",p,4,BASE+offset,PAGE)
    return bytes(p)

def checked_response(req,r):
    if len(r)!=64 or r[0]!=req[0] or r[1]!=0:
        raise RuntimeError(f"Respuesta DFU inesperada: {bytes(r).hex()}")
    return bytes(r)

class DFU:
    def __enter__(self):
        import usb.core,usb.util
        self.util=usb.util
        ds=list(usb.core.find(find_all=True,idVendor=0x342d,idProduct=0xdfa3))
        if len(ds)!=1: raise RuntimeError("Se necesita exactamente un dispositivo DFU 342d:dfa3")
        self.d=ds[0];self.detached=self.d.is_kernel_driver_active(0);self.claimed=False
        try:
            if self.detached: self.d.detach_kernel_driver(0)
            self.util.claim_interface(self.d,0);self.claimed=True
            info=self.exchange(bytes([1])+bytes(63))
            if info[:16]!=EXPECTED_INFO: raise RuntimeError("Identidad/chip no coincide: "+info.hex())
        except Exception:
            self.__exit__(None,None,None)
            raise
        return self
    def __exit__(self,*exc):
        try:
            if self.claimed:self.util.release_interface(self.d,0)
            if self.detached:self.d.attach_kernel_driver(0)
        finally:self.util.dispose_resources(self.d)
    def exchange(self,p,interrupt=False):
        if len(p)!=64 or p[0] not in (1,0x71,0x63,0x5e,0x65):
            raise ValueError("Comando no autorizado")
        if bool(interrupt)!=(p[0] in (0x5e,0x65)): raise ValueError("Transporte incorrecto")
        # Never automatically repeat an erase or program command after a timeout.
        if self.d.ctrl_transfer(0x21,0x09,0x0300,0,p,timeout=2500)!=64:
            raise RuntimeError("Solicitud incompleta")
        if interrupt:
            r=self.d.read(0x81,64,timeout=12000)
        else:
            r=self.d.ctrl_transfer(0xa1,0x01,0x0300,0,64,timeout=2500)
        return checked_response(p,r)

def read_flash(dev):
    result=bytearray()
    for off in range(0,32768,60):
        n=min(60,32768-off)
        r=dev.exchange(read_packet(off,n))
        result.extend(r[2:2+n])
    return bytes(result)

def assert_match(actual,expected,message):
    if actual!=expected:
        diff=next((i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b),None)
        where=f"0x{BASE+diff:08x}" if diff is not None else "longitud"
        raise RuntimeError(f"{message}; diferencia en {where}. NO REINICIAR.")

def allowed_current(actual,original):
    if len(actual)!=len(original):raise ValueError("Tamaño inesperado")
    for off in range(0,len(original),PAGE):
        if off not in ALLOWED and actual[off:off+PAGE]!=original[off:off+PAGE]:
            raise RuntimeError(f"Región ajena a la etapa 2 modificada: 0x{BASE+off:08x}. No se escribirá nada.")

def selective(dev,original,target,install=False,log=print):
    actual=read_flash(dev)
    allowed_current(actual,original)
    if install:assert_match(actual,original,"El dispositivo no contiene la etapa 1 verificada")
    working=bytearray(actual)
    for off in ALLOWED:
        new=target[off:off+PAGE]
        if working[off:off+PAGE]==new:continue
        log(f"Bloque 0x{BASE+off:08x}: borrado selectivo")
        dev.exchange(erase_packet(off),interrupt=True)
        working[off:off+PAGE]=b"\xff"*PAGE
        assert_match(read_flash(dev),working,"Borrado diferente al esperado")
        if new!=b"\xff"*PAGE:
            for j in range(0,PAGE,60):
                dev.exchange(buffer_packet(j,new[j:j+60]))
            dev.exchange(program_packet(off),interrupt=True)
            working[off:off+PAGE]=new
            assert_match(read_flash(dev),working,"Verificación después de programar fallida")
        log(f"Bloque 0x{BASE+off:08x}: verificado")
    assert_match(read_flash(dev),target,"Verificación final fallida")
    log("SHA256 comprobado en el dispositivo: "+sha(target))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path)
    p.add_argument("second",type=Path)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--install",action="store_true")
    g.add_argument("--restore",action="store_true")
    a=p.parse_args()
    original=a.original.read_bytes();validate(original)
    if original!=a.second.read_bytes():raise SystemExit("Respaldos distintos")
    baseline=stage1_build(original)
    patched=stage2_build(original)
    assert tuple(pages(baseline,patched))==ALLOWED
    if not (a.install or a.restore):
        print("Plan solamente:",", ".join(f"0x{BASE+o:08x}" for o in ALLOWED))
        print("SHA256 destino:",sha(patched));return
    print("ADVERTENCIA: modificación experimental. No hay recuperación física confirmada.")
    print("Si el teclado no arranca o pierde acceso a DFU puede quedar inutilizable.")
    print("Se escriben solo cuatro páginas; NO desconectes el teclado durante el proceso.")
    phrase="INSTALAR ETAPA 2" if a.install else "RESTAURAR ETAPA 1"
    if input(f"Escribe exactamente {phrase}: ")!=phrase:
        raise SystemExit("Cancelado, no se escribió nada.")
    try:
        with DFU() as dev:
            selective(dev,baseline,patched if a.install else baseline,install=a.install)
        print("VERIFICACION COMPLETA. El teclado sigue en DFU; no se solicitó reinicio.")
    except Exception as e:
        print("ERROR:",e)
        print("No reinicies. Conserva DFU y comparte la salida. No repetir comandos al azar.")
        raise SystemExit(1)

if __name__=="__main__":main()
