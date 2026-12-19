#!/usr/bin/env python3
"""Read-only USB preflight for the exact RFG61 bootloader. No flash writes."""
import argparse, struct
from pathlib import Path
from firmware_lab import validate, sha, crc
from stage1 import build, pages, BASE
import usb.core
import usb.util

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path)
    p.add_argument("second",type=Path)
    a=p.parse_args()
    original=a.original.read_bytes()
    validate(original)
    if a.second.read_bytes()!=original:
        raise SystemExit("Los respaldos no son idénticos")
    desired=build(original)
    ds=list(usb.core.find(find_all=True,idVendor=0x342d,idProduct=0xdfa3))
    if len(ds)!=1: raise SystemExit("Se necesita exactamente un RFG61 en DFU")
    d=ds[0]
    detached=d.is_kernel_driver_active(0)
    claimed=False
    try:
        if detached: d.detach_kernel_driver(0)
        usb.util.claim_interface(d,0)
        claimed=True
        def exchange(r):
            assert len(r)==64 and r[0] in (1,0x71)
            if d.ctrl_transfer(0x21,0x09,0x0300,0,r,timeout=2000)!=64:
                raise RuntimeError("Solicitud incompleta")
            data=bytes(d.ctrl_transfer(0xa1,0x01,0x0300,0,64,timeout=2000))
            if len(data)!=64 or data[0]!=r[0] or data[1]!=0:
                raise RuntimeError(data.hex())
            return data
        info=exchange(bytes([1])+bytes(63))
        chip,flash,ram=struct.unpack_from("<III",info,4)
        print(f"DFU {info[3]>>4}.{info[3]&15}; MCU ID: 0x{chip:08x}; flash: {flash}; SRAM: {ram}")
        if info[2]!=13 or chip!=0x300029b5 or flash!=32768 or ram!=4096:
            raise SystemExit("Identidad inesperada")
        actual=bytearray()
        for off in range(0,flash,60):
            n=min(60,flash-off)
            req=bytearray(64)
            req[0]=0x71
            struct.pack_into("<IH",req,4,BASE+off,n)
            actual.extend(exchange(req)[2:2+n])
        if actual!=original: raise SystemExit("La memoria actual no coincide con el respaldo.")
        print("Lectura actual: idéntica a los respaldos",sha(actual))
        print("Bloques propuestos:",", ".join(f"0x{BASE+x:08x}" for x in pages(original,desired)))
        print(f"CRC propuesto: {crc(desired):08x}")
        print("PREFLIGHT OK (solo lectura, no flasheado)")
    finally:
        if claimed: usb.util.release_interface(d,0)
        if detached: d.attach_kernel_driver(0)
        usb.util.dispose_resources(d)
if __name__=="__main__":
    main()
