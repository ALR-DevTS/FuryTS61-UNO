# RFG61 Stage 2 Hotfix 0.2 — static audit

**Unofficial, experimental; no warranty. Never flash merely to upgrade UNO. A failed firmware change may render the keyboard unusable. Only one physical unit was tested by the maintainer. Windows is experimental and has not been tested on a physical keyboard.**

## Identity and scope
The developer-supplied local 32,768-byte backup was checked against SHA-256
`697efca7cdc85498ef52d165ecd172d906757434ec3eb13604ae5019ce33299a`.
The exact Stage 2 Hotfix image was reconstructed in memory: SHA-256
`9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed`,
matching the maintainer's reported post-install readback. CRC32 `09d78929`.
This verifies the supplied inputs and reconstructs the image, not the currently attached device.

No complete vendor firmware or patched derivative is distributed; the public manifest contains only the project's replacement bytes and hashes for the original/replaced ranges. The original 0x08000000–0x080001ff bootloader and 0x08007a00–0x08007fff settings are unchanged.

| Address (flash) | Purpose |
| --- | --- |
| 0x08000200 | Application stack top set to 0x20000bb8 |
| 0x0800021c–0x08000223 | Application length 0x6034 and CRC |
| 0x08000394 | Reset routine stack initializer corrected by Hotfix 0.2 |
| 0x08004fd4 | Render call hook to 0x08006200 |
| 0x0800522c | HID dispatch call hook to 0x08006000 |
| 0x08006000–0x0800611f | 288-byte custom HID dispatch |
| 0x08006200–0x08006233 | 52-byte render guard |

See [assembly](audit/custom-dispatch.s), [render guard](audit/custom-render.s) and [byte-level replacement manifest](audit/hotfix-manifest.json).

## Block and frame audit
The shipped dispatcher already checks, before its write loop, both `1 <= n <= 19` and `start + n <= 116`. Both values are loaded as unsigned bytes, then added in a 32-bit register. The original LED writer further checks that the slot is below 116. For three bytes per slot, the last legal write is at offset 347, inside the 348-byte RGB buffer. UNO 4.5 also checks packet shape and range before either HID backend can write. The dispatch assumes the vendor HID receive buffer contains the normal fixed-size report; this is not a proof of safety for every malformed USB transfer.

Static Thumb disassembly of the supplied stock backup (LLVM ARM disassembler) and the locally reconstructed patch show these call paths:

- Custom op 2 → `0x08004a04` → `0x08005370`: RGB conversion/copy to `0x2000055c + 3*slot`; the length-three path in the memory-copy helper `0x080003f6` writes SRAM bytes. No direct call to `0x08002604` or `0x08002614` in that executed path.
- Custom op 3 → `0x080052e8` → `0x08000758`: bit manipulation on the peripheral register at `0x40012400` (bit mask 2), not the flash-save entry points. No direct call to either save routine.
- Op 1 initializes the RAM flag, snapshots a RAM configuration word, and fills the 116-slot RGB buffer via the same RGB writer. Op 4 clears the RAM flag and render phase; it does not call the save routine.
- `0x08002604` sets a pending byte in SRAM; `0x08002614` checks that byte and has a separate deferred-save path (including an indirect call). The reviewed custom command paths do not directly call either entry point. This does **not** rule out asynchronous events or other native firmware code saving unrelated settings. It is not a whole-firmware proof, endurance test, or physical measurement of flash writes.

Firmware does not implement a host-heartbeat timeout. UNO 4.5 sends the custom exit command on normal shutdown, stop of a detached session and handoff, provided it owns the active mode and can still communicate. Unplugged hardware, process kill or crash cannot acknowledge exit. A power cycle is expected to clear volatile custom state, but this is not a validated recovery method. No new firmware is needed for this application update.

## Recovery status — NOT physically validated
The original and second backup were previously reported identical, and software entry into WB HID DFU (342d:dfa3) was reported on one unit. That path depends on working firmware. A physical recovery path independent of firmware has **not** been established; no reset pad, button or bridge is claimed. Do not short unidentified PCB pads. Obtain the board revision and a documented recovery procedure from the manufacturer before further firmware work. Do not flash when you cannot recover the device.

Offline validation and private reproduction, from a directory containing the source tree:

```bash
python3 firmware/audit/verify.py ~/RFG61-original.bin ~/RFG61-second.bin
```

The tool requires both identical backups, exact original hash, valid length and original CRC, and verifies the final image hash. It sends no USB commands. An optional `--private-output` writes a new local image only, never overwriting an existing file. Keep the backup and derived image private; neither is included here. This is not a flashing/restoration procedure. There is no in-app flasher. A recovery via the prior experimental DFU tool is not a proven hardware-independent recovery.

The default LED map is the 5×14 table at file offset 0x5554 (flash 0x08005554) with 0xff holes omitted in row order. This equals the previously shipped 61 entries; physical confirmation on other keyboards is still necessary.

## 4.6 deeper static review — indirect paths and aliases

The following addresses come from the shipped assembly and disassembly of the
private stock backup; this is not a whole-program pointer/interrupt analysis.
All addresses below are absolute. Native commands delegated through 0x08004ff4
are outside the constrained custom-op-2/3 paths.

| Address / range | Custom access | Identified other access / remaining uncertainty |
|---|---|---|
| 0x20000491–0x200004d0 | Request bytes 0–63, reads only, bounded by n and start | 0x08005214 loads the request pointer at 0x0800522a; producer/DMA aliases not fully traced |
| 0x20000451–0x20000458 | Reply bytes 0–7, writes | 0x08005214 zeroes the full response and passes it to USB transmit at 0x0800523a; other readers not exhaustively traced |
| 0x20000bb8–0x20000bbb | Custom magic flag (read/write) | Dispatch and render guard; other readers/stack collision under interrupts not verified |
| 0x20000bbc–0x20000bbf | Saved config word (read/write) | Dispatch and render guard; other aliases not verified |
| 0x20000118–0x2000011b | Configuration snapshot, read only | 0x080046a0 reads configuration; 0x08002788 initializes settings and marks pending; 0x08002614 passes eight bytes starting at 0x20000118 to save |
| 0x2000011c–0x2000011f | No direct custom access | Included in 0x08002614 save source; indirect aliases not verified |
| 0x20000103 | Clear render phase on exit or configuration mismatch | 0x080046c0 reads phase, 0x080046e4/4734 write phase; distinct from pending flag |
| 0x20000104 | No direct custom access | 0x08002606 reads, 0x0800260a ORs pending flags; 0x0800261c reads, 0x0800263a clears |
| 0x2000055c–0x200006b7 | RGB slots, write via 0x08004a04/0x08005370 (op 1 fills via 0x08004a18) | Native rendering writes same buffer; complete list of readers, DMA and pointer aliasing not verified |
| 0x40012400 | Custom commit read/modify/write bit mask 2 via 0x080052e8/0x08000758 | Peripheral identity, DMA/IRQ side effects and all other readers not verified |
| Stack below 0x20000bb8 | Push/pop and called routine temporary storage, dynamic addresses | Maximum interrupt nesting and stack high-water mark not verified |
| 0x08007a00–0x08007fff | No direct custom writes identified | Deferred native settings write path below; runtime flash activity not measured |

**Deferred save:** 0x08002604 loads base 0x20000100 and ORs the pending
byte at +4. 0x08002614 checks this byte when its argument is zero. Its
indirect BLX at 0x08002626 resolves through table 0x08005538 + 24
(0x08005550, pointer 0x080052d9) to Thumb code at 0x080052d8.
That callback tests word 0x200001b8 (base 0x200001b4 + 4).
If zero, 0x08002614 calls 0x08002768 with offset 4, source 0x20000118,
length 8, then clears pending. 0x08002768 calls 0x08002cf6, which
adds 0x7a00 to the offset, checks bounds and implements a flash-page
read/modify/erase/program path. Thus the deferred settings save can change
0x08007a04–0x08007a0b (and erase/program the encompassing page).
0x08002788 is an example of a native configuration writer that calls 0x08002604.
No direct write to the pending byte or saved config bytes was found in
custom ops 2/3. The flag at 0x20000103 is NOT the pending byte.
The complete indirect graph, all references to these ranges, possible
peripheral-triggered callbacks and flash endurance are **NOT VERIFIED**.
We cannot assert that custom playback never writes flash. On-device persistent
profiles are therefore not implemented.

**Readback provenance:** the previous installer source `flash_fix.py`,
function `selective`, calls `read_flash(dev)` after the final write and
asserts byte-for-byte equality to target before printing
“SHA256 comprobado en el dispositivo”. The printed SHA is calculated from
the target, not a separately hashed dump; equality is checked first.
The maintainer supplied the matching terminal log. No current hardware
readback was performed here, and the log alone is not independent
attestation of present firmware. Runtime protocol detection is not a hash.

**Recovery checklist (NOT PROVEN):** (1) identify the exact PCB revision;
(2) obtain manufacturer documentation of a hardware-only bootloader entry
for that revision; no button or bridge is known; (3) make sure two identical
private backups match the expected hash and keep a spare keyboard; (4) verify
DFU enumeration and obtain a revision-specific documented restoration tool;
(5) restoration and post-write readback/normal enumeration require a physical
test. Steps 2–5 are not established; there is no validated step-by-step
restoration procedure. No app flash option is offered, even with a matching
VID/PID, HID descriptor, state or backup. Existing custom protocol detection
does not authorize flashing; unrecognized custom protocol falls back to native.

**Privacy:** `reactive.py` reads only model-filtered Linux event devices,
keeps a bounded transient event buffer and does not log key values.
Windows Raw Input uses device filtering; physical behavior untested.
`song_colors.py` and `now_playing.py` use local MPRIS/WinRT, bounded
in-memory thumbnails/palettes, and on Linux optional direct HTTPS artwork
fetches from the explicit CDN allowlist in `song_colors.py` (no redirects,
credentials, proxies or arbitrary hosts). They do not transmit song titles
or log song metadata. Local artwork is read only when supplied by a player.
Network traffic and Windows behavior have not been independently captured.
