# UNO 4.6 offline review results

No firmware was written or connected; only documentation in the firmware
directory changed. The prior original backup was rechecked offline and the
hotfix reconstructed in memory. This used one local copy as both verifier
inputs, not two new independent hardware dumps. Earlier user-reported hashes
of two separate backups matched. The prior reported installer readback is
not a new measurement. The expected hotfix SHA-256 is
9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed.

| Block | Offline outcome | Not verified |
|---|---|---|
| A | Four focused test scripts passed; static disassembly traced deferred flag, callback and save source; offline hash reconstruction matched | All indirect writers, IRQ/DMA, flash endurance, present firmware hash, physical recovery, real udev |
| B | Six focused test scripts passed; additional 4.6 test checks opt-in console, packet and exit trace with simulated HID | Real disconnect timing, rendered dialogs, actual HID ACK and throughput |
| C | Six focused scripts passed; additional 4.6 tests check bounded JSON, manual offset, palette, report privacy and transient service arguments | Real player/network, true audio/LED latency, USB polling, real evdev, actual user-session systemd |
| D | Translation suite and Python compile checks passed | Tk graphical smoke test unavailable: Xorg dummy could not establish a display listener |
| E | Full 15 offline scripts passed; packaging checks verify original audit source is unchanged, archive contents and AUR hashes | Windows executable build/physical testing, real Arch makepkg/AUR publication |

Exact approved commands (copy only; not executed in this review):

## RGB only

```bash
printf '%s\n' 'SUBSYSTEM=="hidraw", KERNELS=="0003:0603:0061.*", IMPORT{builtin}="usb_id"' 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="0603", ATTRS{idProduct}=="0061", ENV{ID_VENDOR_ID}=="0603", ENV{ID_MODEL_ID}=="0061", ENV{ID_USB_INTERFACE_NUM}=="02", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/70-furyts61-uno.rules
sudo udevadm control --reload-rules
```

## Optional Gamer only

```bash
printf '%s\n' 'SUBSYSTEM=="input", KERNEL=="event*", ATTRS{idVendor}=="0603", ATTRS{idProduct}=="0061", ENV{ID_INPUT_KEYBOARD}=="1", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/71-furyts61-uno-gamer.rules
sudo udevadm control --reload-rules
```

Commands only write the named rule file and reload rules. Existing old rules must be reviewed separately. Gamer access does not run without app consent.

## Test output

```text
--- test_background.py
Background visualizer: Spectrum · 0 FPS
Background visualizer stopped.
Background Gaming: FNF lanes · 0 FPS
Background visualizer stopped.
PASS: detached Music/Gaming frames, exclusive HID lease, GUI handback, stop/restore, startup failure and profile migration.
--- test_color_wheel.py
PASS: HSV wheel, HEX/RGB round-trip, drag interpolation, system font fallback, 10 distinct audio effects and saved profiles.
--- test_dashboard.py
PASS: Home routing, actual app/FPS state, color strip, OFL fonts and transparent keyboard image.
--- test_hardware_setup.py
PASS: native-first detection, stock write protection, optional permissions, unique confirmed map, bounded diagnostics.
--- test_i18n.py
PASS: 3 languages, effect/theme coverage, placeholders, locale detection, persistence and canonical LED output.
--- test_macros.py
........
----------------------------------------------------------------------
Ran 8 tests in 0.514s

OK
--- test_now_playing.py
PASS: local MPRIS / WinRT track selection, paused state, bounded cover images, polling and cleanup.
--- test_reactive.py
PASS: 28 reactive styles, FNF custom lane colors/mapping, audio spectrum and hybrid palette, device-specific key indices, cover extraction, fallback, all 86 music styles, settings migration.
--- test_review46.py
PASS: console opt-in, real transport mock exit trace, manual audio delay, cover transitions, strict JSON, private compatibility report, transient service arguments.
--- test_safety45.py
PASS: exact matrix, runtime HID allowlist, counters, malformed blocks rejected, native exit, hotfix manifest.
--- test_smoothing.py
......
----------------------------------------------------------------------
Ran 6 tests in 0.038s

OK
--- test_startup_setup.py
PASS: initial setup, notice acceptance, reset without profile loss, variant PNGs, Linux/Windows USB presence.
--- test_studio.py
PASS: mapa 61 teclas, escalado, siete bloques de 19, commit, segunda trama y salida.
--- test_themes.py
PASS: 11 themes, selection persistence, migration, logo PNG and 86 effects.
--- test_windows_backend.py
PASS: vendor-only HID enumeration, 64/65-byte reports, seven-block/per-key protocol, malformed replies, WASAPI loopback-only capture and cleanup.
```
