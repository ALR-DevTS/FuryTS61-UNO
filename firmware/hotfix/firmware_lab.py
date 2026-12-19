#!/usr/bin/env python3
"""Build an OFFLINE research image for exactly one known RFG61 backup.
No USB, no flash, no bootloader writes. Use selftest.py before hardware work.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import zlib

EXPECTED = "697efca7cdc85498ef52d165ecd172d906757434ec3eb13604ae5019ce33299a"
BASE = 0x08000000
APP = 0x200
CFG = 0x7a00
DISPATCH = BASE + 0x6000
RENDER = BASE + 0x6200
NEW_SP = 0x20000bb8
HERE = Path(__file__).resolve().parent

def sha(data):
    return hashlib.sha256(data).hexdigest()

def word(data, off):
    return struct.unpack_from("<I", data, off)[0]

def crc(data):
    length = word(data, APP + 0x1c)
    if length % 4 or not 0x200 < length <= CFG - APP:
        raise ValueError("Longitud de aplicación fuera de límites")
    app = bytearray(data[APP:APP+length])
    app[0x1c:0x24] = bytes(8)
    return zlib.crc32(app)

def validate(data):
    if len(data) != 32768 or sha(data) != EXPECTED:
        raise ValueError("Copia distinta a la revisión estudiada; no se modificará")
    if word(data, APP) != 0x20000bc0 or word(data, APP+0x1c) != 0x598c:
        raise ValueError("Cabecera inesperada")
    if crc(data) != word(data, APP+0x20):
        raise ValueError("CRC original inválido")
    if data[0x5b8c:CFG] != b"\xff" * (CFG-0x5b8c):
        raise ValueError("Zona de extensión no vacía")

def thumb_bl(source, target):
    # Thumb BL T1: ARMv6-M-compatible, no assembler needed to build.
    d = target - (source + 4)
    if d & 1 or not -(1<<24) <= d < (1<<24):
        raise ValueError("Destino BL fuera de límites")
    s = (d >> 24) & 1
    i1, i2 = (d >> 23) & 1, (d >> 22) & 1
    j1, j2 = 1 ^ i1 ^ s, 1 ^ i2 ^ s
    return struct.pack("<HH", 0xf000 | (s<<10) | ((d>>12)&0x3ff),
                       0xd000 | (j1<<13) | (j2<<11) | ((d>>1)&0x7ff))

# Original executable code from this project only; no stock firmware included.
DISPATCH_CODE = bytes.fromhex("f8b504460d462278862a0dd0852a06d16278022a03d3062a01d800f06ff820462946fef7e7fff8bd6278542af7d1a278532af4d1e278022af1d12279002a45d0012a28d0042a38d0022a03d0032a01d001263ce02e4801682e4b994232d141682d4b1b6899422bd1032a23d06679a779012f29d3132f27d8f019742824d80734304621786278a378fef7bcfc01360334013ff5d11ae0204801680322114211d01b4841601b490160002000210022fef7b3fc0be0fff718f908e000f01ff805e000f01cf8022602e0032600e0002686202870542068705320a8700220e8702e710b4801680b4a0020914200d1012068711320a8717420e8710020f8bd04480168044a914203d100210160044801707047b80b0020424752461801002003010020")
RENDER_CODE = bytes.fromhex("10b508480168084a914208d14168074a1268914205d00021016005480170fef73ffa10bdb80b0020424752461801002003010020")

def build(original):
    validate(original)
    image = bytearray(original)
    patches = [(0x522c, 0x08004ff4, DISPATCH), (0x4fd4, 0x080046a0, RENDER)]
    for off, old, new in patches:
        if image[off:off+4] != thumb_bl(BASE+off, old):
            raise ValueError("Instrucción original inesperada")
        image[off:off+4] = thumb_bl(BASE+off, new)
    for addr, blob in [(DISPATCH, DISPATCH_CODE), (RENDER, RENDER_CODE)]:
        off = addr-BASE
        image[off:off+len(blob)] = blob
    # Reserve two words above the application stack. Hardware stack headroom
    # and physical LED ordering have not been established.
    struct.pack_into("<I", image, APP, NEW_SP)
    end = RENDER - BASE + len(RENDER_CODE)
    length = ((end+3)&~3)-APP
    struct.pack_into("<I", image, APP+0x1c, length)
    struct.pack_into("<I", image, APP+0x20, crc(image))
    assert image[:APP] == original[:APP]
    assert image[CFG:] == original[CFG:]
    assert crc(image) == word(image, APP+0x20)
    return bytes(image)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("original", type=Path)
    ap.add_argument("--build-offline", action="store_true",
                    help="Generar imagen experimental NO APTA PARA FLASHEAR")
    args = ap.parse_args()
    original = args.original.read_bytes()
    validate(original)
    print("SHA256 original verificado:", sha(original))
    print("CRC original:", f"{crc(original):08x}")
    result = build(original)
    print("CRC experimental:", f"{crc(result):08x}")
    print("Bootloader y configuración: idénticos")
    print("SHA256 experimental:", sha(result))
    if args.build_offline:
        out = Path("RFG61-lab-NO-FLASH.bin")
        with out.open("xb") as f:
            f.write(result)
        print("Imagen de laboratorio:", out)
    else:
        print("Solo análisis: no se creó ningún archivo de firmware.")
    print("NO FLASHEAR: falta validar MCU, pila en hardware y recuperación.")

if __name__ == "__main__":
    main()
