#!/usr/bin/env python3
"""Offline stage-1 probe for the exact RFG61 backup. No USB writes."""
import argparse
from pathlib import Path
import struct
from firmware_lab import validate, crc, sha, word, thumb_bl, BASE, APP, CFG
PAGE=512
HOOK=0x522c
CODE=0x6000
PROBE=bytes.fromhex(Path(__file__).with_name("probe.hex").read_text().strip())

def build(original):
    validate(original)
    result=bytearray(original)
    assert original[HOOK:HOOK+4]==thumb_bl(BASE+HOOK,0x08004ff4)
    result[HOOK:HOOK+4]=thumb_bl(BASE+HOOK,BASE+CODE)
    assert original[CODE:CODE+len(PROBE)]==b"\xff"*len(PROBE)
    result[CODE:CODE+len(PROBE)]=PROBE
    struct.pack_into("<I",result,APP+0x1c,((CODE+len(PROBE)+3)&~3)-APP)
    struct.pack_into("<I",result,APP+0x20,crc(result))
    assert result[:APP]==original[:APP]
    assert result[CFG:]==original[CFG:]
    assert result[APP:APP+0x1c]==original[APP:APP+0x1c]
    assert crc(result)==word(result,APP+0x20)
    assert pages(original,result)==[0x6000,0x5200,0x0200]
    return bytes(result)

def pages(old,new):
    changed=[i for i in range(0,len(old),PAGE) if old[i:i+PAGE]!=new[i:i+PAGE]]
    # Write extension first, hook second, header last IF future approved
    # hardware tool establishes the page size and supports this ordering.
    return sorted(changed,reverse=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path)
    p.add_argument("second",type=Path)
    a=p.parse_args()
    first=a.original.read_bytes()
    second=a.second.read_bytes()
    if first!=second: raise SystemExit("Los respaldos no son idénticos")
    result=build(first)
    print("Copias idénticas:",sha(first))
    print("CRC etapa 1:",f"{crc(result):08x}")
    print("SHA256 etapa 1:",sha(result))
    print("Bloques diferentes:",", ".join(f"0x{BASE+n:08x}" for n in pages(first,result)))
    print("Vector de arranque, pila, renderizador, bootloader y configuración: intactos")
    print("Simulación de imagen solamente; no se han enviado comandos al teclado.")
if __name__=="__main__":
    main()
