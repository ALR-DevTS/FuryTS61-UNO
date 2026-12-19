# Experimental firmware — RFG61 Stage 2 Hotfix

**Not part of ordinary app installation.** These tools investigate one particular RFG61 revision. The final patch and per-key lighting were demonstrated on one unit. A physical recovery method is not confirmed; if the keyboard cannot boot or enter DFU, it may become unusable. Backups do not guarantee recovery.

If the hotfix already works on your device, **do not repeat these stages**.

## Exact reference revision

- Normal USB ID: `0603:0061`; bootloader ID: `342d:dfa3`.
- DFU 0.4, MCU ID `0x300029b5`, flash 32768 bytes, SRAM 4096 bytes.
- Reference stock backup SHA-256:
  `697efca7cdc85498ef52d165ecd172d906757434ec3eb13604ae5019ce33299a`.
- Final Hotfix 0.2 SHA-256:
  `9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed`.

Matching VID/PID is not enough. The installers require two identical backups with the exact expected original SHA-256, check DFU identity and compare existing flash content. Never disable the checks to force a different revision. Stock firmware is not included.

## Before modifying anything

- Read the complete guide. Do not proceed unless you accept the possibility of losing use of the keyboard.
- Use a second keyboard, stable USB connection and stable power.
- Store private backup copies outside the repository and preferably on separate storage.
- Do not use generic updaters or perform a full chip erase.

CachyOS / Arch:

```bash
sudo pacman -S --needed python-pyusb libusb usbutils
```

From the repository root, with exactly one RFG61 in normal mode:

```bash
sudo python3 firmware/enter_dfu.py
lsusb -d 342d:dfa3
```

The DFU request was verified on the reference unit. Stop if the bootloader does not appear or the identity differs.

## Read-only backups and validation

With DFU active and exactly one DFU device connected:

```bash
sudo python3 firmware/stage1/backup.py ~/RFG61-backup
sha256sum ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin
sudo python3 firmware/stage1/preflight.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin
```

The script reads two independent copies without writing flash. Both must match the reference hash. **Do not proceed** on any mismatch or other error. Never publish backups.

## Experimental stages

The installers require explicit manual confirmation, verify each page and the complete image and leave DFU active. Do not disconnect while writing or reset after an error. The original installers use their historical Spanish confirmation phrases below; enter the exact phrase printed by the installer.

1. From the verified stock firmware, in DFU:

   ```bash
   sudo python3 firmware/stage1/flash_stage1.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin --install
   ```

   Confirmation: `INSTALAR ETAPA 1`. Only after `VERIFICACION COMPLETA` (full verification) reconnect and check `lsusb -d 0603:0061`. Enter DFU again.

2. From Stage 1, in DFU:

   ```bash
   sudo python3 firmware/stage2/flash_stage2.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin --install
   ```

   Confirmation: `INSTALAR ETAPA 2`. **Do not try custom RGB on Stage 2 before installing the hotfix**; starting custom mode caused a reset. After full verification stay in DFU for the correction.

3. From Stage 2, in DFU:

   ```bash
   sudo python3 firmware/hotfix/flash_fix.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin --install
   ```

   Confirmation: `APLICAR CORRECCION`. Confirm the final SHA-256 above. Only after full verification reconnect and check normal USB ID `0603:0061`.

4. Install the udev permissions described in the [main README](../README.md), then query status before attempting to change lighting:

   ```bash
   python3 firmware/hotfix/custom_rgb.py
   ```

   Open FuryRGB TS61 and try low-brightness colors.

Without `--install` or `--restore`, the stage installers show a plan without writing. If any step fails, stay in DFU and investigate the error instead of repeating random commands.

## Restore stock firmware

Only while DFU remains accessible, restore in reverse order: Hotfix → Stage 2 → Stage 1 → stock. Use the same two backups and each corresponding installer with `--restore` instead of `--install`. Verify each result before proceeding; remain in DFU throughout. No physical unbrick procedure is confirmed.

## Offline tests

Each stage's `test_flash.py` uses a simulated device and takes a private original backup as input. Stage 1 and Stage 2 `selftest.py` require Unicorn for ARM emulation. Generated firmware files are not included. The individual stage notes record historical development results; the final hotfix was later tested successfully by the maintainer.
