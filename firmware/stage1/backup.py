#!/usr/bin/env python3
"""Read two independent copies of the original RFG61 firmware. No erase/write."""
import argparse
from pathlib import Path
from flash_stage1 import DFU, read_flash
from firmware_lab import sha, validate

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, help="Private backup directory outside the repository")
    a = p.parse_args()
    a.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    paths = [a.directory / "RFG61-original.bin", a.directory / "RFG61-second.bin"]
    if any(x.exists() for x in paths):
        p.error("Backup exists. Use a new directory; never overwrite a backup.")
    with DFU() as device:
        first = read_flash(device)
        second = read_flash(device)
    # Preserve both independent reads privately even if they fail the known-revision check.
    for path, data in zip(paths, (first, second)):
        with path.open("xb") as f:
            f.write(data)
        path.chmod(0o600)
        print(path.name, len(data), sha(data))
    if first != second:
        raise SystemExit("Different reads. Stop; do not flash.")
    validate(first)
    print("Two identical backups of the known stock revision. No flash modified.")

if __name__ == "__main__":
    main()
