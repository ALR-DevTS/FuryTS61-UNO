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

