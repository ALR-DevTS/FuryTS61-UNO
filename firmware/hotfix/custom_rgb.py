#!/usr/bin/env python3
"""Low-brightness physical RGB test for FuryRGB stage 2."""
import argparse, os, select, time
from pathlib import Path
MAGIC=bytes.fromhex("86 54 53 02")
def device():
    nodes=[]
    for p in Path("/sys/bus/hid/devices").glob("0003:0603:0061.*"):
        if (p/"report_descriptor").read_bytes().startswith(bytes.fromhex("06 00 ff 09 01")):
            nodes.extend((p/"hidraw").iterdir())
    if len(nodes)!=1:raise RuntimeError("Se requiere exactamente un RFG61")
    return "/dev/"+nodes[0].name
def main():
    p=argparse.ArgumentParser(description=__doc__)
    a=p.add_mutually_exclusive_group()
    a.add_argument("--test",action="store_true")
    a.add_argument("--exit",action="store_true")
    args=p.parse_args()
    with open(device(),"r+b",buffering=0) as f:
        def cmd(op,extra=b""):
            packet=bytes(1)+MAGIC+bytes([op])+extra
            if len(packet)>65:raise ValueError("Paquete demasiado largo")
            if f.write(packet.ljust(65,b"\0"))!=65:raise RuntimeError("Escritura incompleta")
            if not select.select([f],[],[],2)[0]:raise RuntimeError("Sin respuesta")
            r=f.read(64)
            if len(r)!=64 or r[:4]!=MAGIC or r[4]!=0 or r[6:8]!=bytes([19,116]):
                raise RuntimeError("Respuesta inesperada: "+r.hex(" "))
            print("Respuesta:",r[:8].hex(" "))
            return r
        cmd(0)
        if args.exit:cmd(4)
        if args.test:
            cmd(1);cmd(3)
            print("Observa: se solicitó apagar el búfer durante un segundo.")
            time.sleep(1)
            for start in range(0,116,19):
                n=min(19,116-start)
                colors=bytes(c for i in range(start,start+n) for c in ((32,0,0) if i%2==0 else (0,0,32)))
                cmd(2,bytes([start,n])+colors)
            cmd(3)
            print("Patrón rojo/azul solicitado. No se guardó en flash. --exit devuelve el modo nativo.")
if __name__=="__main__":main()
