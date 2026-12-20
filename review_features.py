"""Bounded, local helpers for UNO. No flashing, key logging or automatic startup."""
import json
import re
import subprocess
import sys
from collections import deque
from pathlib import Path

ORIGINAL_HASH="697efca7cdc85498ef52d165ecd172d906757434ec3eb13604ae5019ce33299a"
HOTFIX_HASH="9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed"
MAX_PROFILE_BYTES=65536
MAX_OFFSET=250
SERVICE="furyts61-uno-music"

def unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("Duplicate JSON field")
        out[k]=v
    return out

def reject_constant(_):
    raise ValueError("Non-finite JSON number")

def read_profile(path):
    with Path(path).open("rb") as src:raw=src.read(MAX_PROFILE_BYTES+1)
    if len(raw)>MAX_PROFILE_BYTES:raise ValueError("Profile exceeds 64 KiB")
    try:
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_pairs,parse_constant=reject_constant)
    except (UnicodeError,RecursionError) as exc:raise ValueError("Invalid JSON") from exc
    if not isinstance(obj,dict):raise ValueError("Expected a profile object")
    return obj

class AudioOffset:
    """Delay RGB's audio envelope, never audio playback or actual keystrokes."""
    def __init__(self):self.samples=deque(maxlen=512)
    def reset(self):self.samples.clear()
    def apply(self,levels,now,ms):
        if type(ms) is not int or not 0<=ms<=MAX_OFFSET:raise ValueError("Invalid offset")
        if not ms:self.reset();return levels
        self.samples.append((now,tuple(levels)))
        target=now-ms/1000
        while len(self.samples)>1 and self.samples[1][0]<=target:self.samples.popleft()
        if self.samples[0][0]>target:return (0,0,0)
        return self.samples[0][1]

# Descriptor numbers only; never serial, paths, topology or free-form strings.
_FIELD=re.compile(r"^\s*(bcdUSB|bcdDevice|idVendor|idProduct|bNumInterfaces|bInterfaceNumber|bInterfaceClass|bInterfaceSubClass|bInterfaceProtocol|wDescriptorLength|bEndpointAddress|wMaxPacketSize|bInterval)\s+(0x[0-9a-fA-F]+|[0-9]+(?:\.[0-9]+)?)(?:\s|$)")
def sanitize_usb(output):
    return "\n".join(f"{m[1]} {m[2]}" for line in output.splitlines() if (m:=_FIELD.match(line)))[:12000]

def compatibility_report(mode,runner=subprocess.run,platform=None):
    platform=platform or sys.platform
    descriptor="Unavailable";dfu="Not checked"
    if platform.startswith("linux"):
        try:
            raw=runner(["lsusb","-v","-d","0603:0061"],capture_output=True,text=True,timeout=2)
            descriptor=sanitize_usb(raw.stdout) or "Unavailable"
        except (OSError,subprocess.TimeoutExpired):pass
        try:
            raw=runner(["lsusb","-d","342d:dfa3"],capture_output=True,text=True,timeout=2)
            dfu="Present now" if raw.returncode==0 and re.search(r"\b342d:dfa3\b",raw.stdout,re.I) else "Not detected now (entry not tested)"
        except (OSError,subprocess.TimeoutExpired):pass
    mode=mode if mode in {"custom","native","unknown","permission","absent","busy","demo"} else "unknown"
    return f"FuryTS61 UNO 4.7\nTarget VID/PID: 0603:0061\nProtocol: {mode}\nExpected original SHA-256: {ORIGINAL_HASH}\nExpected hotfix SHA-256: {HOTFIX_HASH}\nCurrent firmware SHA-256: NOT READ / NOT VERIFIED\nDFU 342d:dfa3: {dfu}\nHardware-only recovery: NOT VERIFIED\nUSB descriptor (numeric fields only):\n{descriptor}"

def service_command(app):
    return ["systemd-run","--user","--unit="+SERVICE,"--collect",*app,"music-session"]
