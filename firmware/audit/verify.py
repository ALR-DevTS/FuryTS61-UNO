"""Offline reproduction and verification of the exact known Stage 2 hotfix.

Reads local backups only, writes a private image only if explicitly requested.
No USB, DFU, flash operation or firmware is included.
"""
import argparse
import json
from pathlib import Path
import struct
from patch_source import EXPECTED, APP, BASE, CFG, DISPATCH_CODE, RENDER_CODE, build, crc, sha, validate, word
HOTFIX_HASH="9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed"
REGIONS=((0x200,4),(0x21c,8),(0x394,4),(0x4fd4,4),(0x522c,4),(0x6000,len(DISPATCH_CODE)),(0x6200,len(RENDER_CODE)))

def reconstruct(original):
    validate(original)
    result=bytearray(build(original))
    if word(result,0x394)!=0x20000bc0:raise ValueError("Unexpected stack initializer")
    struct.pack_into("<I",result,0x394,0x20000bb8)
    struct.pack_into("<I",result,APP+0x20,crc(result))
    result=bytes(result)
    if sha(result)!=HOTFIX_HASH:raise ValueError("Hotfix hash mismatch")
    assert result[:APP]==original[:APP] and result[CFG:]==original[CFG:]
    allowed={i for off,n in REGIONS for i in range(off,off+n)}
    if any(i not in allowed for i,(a,b) in enumerate(zip(original,result)) if a!=b):
        raise ValueError("Unexpected changed byte")
    return result

def manifest(original,result):
    return dict(original_sha256=sha(original),patched_sha256=sha(result),
                application_crc32=f"{crc(result):08x}",image_size=len(result),
                regions=[dict(address=f"0x{BASE+off:08x}",offset=f"0x{off:04x}",length=n,
                              original_sha256=sha(original[off:off+n]),replacement_sha256=sha(result[off:off+n]),
                              replacement_hex=result[off:off+n].hex()) for off,n in REGIONS])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path);p.add_argument("second",type=Path)
    p.add_argument("--private-output",type=Path,help="Optional new file, keep private; no flashing")
    a=p.parse_args()
    first=a.original.read_bytes();second=a.second.read_bytes()
    if first!=second:raise SystemExit("Backups differ; stop.")
    result=reconstruct(first)
    print(json.dumps(manifest(first,result),indent=2))
    if a.private_output is not None:
        with a.private_output.open("xb") as stream:stream.write(result)
        print("Private image reconstructed offline. No device contacted.")
if __name__=="__main__":main()
