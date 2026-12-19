from firmware_lab import build, crc, word, NEW_SP, APP
import struct
def fixed(original):
    previous=build(original)
    assert word(previous,0x394)==0x20000bc0
    new=bytearray(previous)
    struct.pack_into("<I",new,0x394,NEW_SP)
    struct.pack_into("<I",new,APP+0x20,crc(new))
    assert word(new,APP)==word(new,0x394)==NEW_SP
    assert previous[:0x200]==new[:0x200] and previous[0x400:]==new[0x400:]
    return bytes(new)
