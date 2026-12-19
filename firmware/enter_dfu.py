#!/usr/bin/env python3
"""Request DFU on the exact normal-mode HID interface. No flash writes."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from furyrgb import discover

def main():
    device = discover()
    print("DFU will temporarily disable normal keyboard input. Use a second keyboard.")
    if input("Type DFU to continue: ") != "DFU":
        print("Cancelled.")
        return
    fd = os.open(device, os.O_RDWR | os.O_NONBLOCK)
    try:
        packet = bytes([0, 0x0b]) + bytes(63)
        if os.write(fd, packet) != len(packet):
            raise RuntimeError("Incomplete HID request")
    finally:
        os.close(fd)
    print("Requested DFU. Check lsusb -d 342d:dfa3. Do not flash if absent.")

if __name__ == "__main__":
    main()
