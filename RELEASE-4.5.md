## What's new in 4.5 — Safety and stability

- Read the [Stage 2 Hotfix audit](firmware/AUDIT.md): exact image hash, modified addresses, replacement-only diff, block bounds, and reviewed RAM/peripheral call paths. No complete proprietary firmware image is distributed. Independent physical bootloader recovery remains **unverified**; do not flash this update.
- Runtime HID commands are checked against an exact allowlist, including packet length and block range. Diagnostic console counts command attempts by type and per last second; forbidden commands are blocked before USB and raise a visible alert. The trace is local to the active process. The renderer never automatically turns native lighting on; if off, turn it on from the keyboard first.
- Closing UNO, stopping background playback or transferring ownership returns the keyboard to native mode when communication is possible. If explicitly continuing background playback, the worker re-enables custom mode; there may be a brief transition. A process crash or unplug cannot guarantee an exit acknowledgment. Firmware contains no new watchdog.
- Default LED matrix is the stock 5×14 table at 0x5554, excluding holes; unchanged mapping from prior releases. New profiles target 30 FPS. 120 FPS is an advanced option with a confirmation warning. Existing profiles retain their selections.
- GUI checks on reinsertion; an active music session can resume after a confirmed USB unplug, rechecking the protocol and sending a whole frame. Gamer is not automatically restarted after input disconnect. An optional user-systemd transient music service is documented below; no service is automatically installed or enabled.
- Windows is experimental, **not tested with physical hardware**. This update has offline tests; a real hardware or systemd session is not yet verified.

Check the supported model: `lsusb | grep 0603:0061`. USB ID alone does not establish exact firmware or board revision.

### Optional Linux systemd user session (music only)

First complete setup, save a valid music profile, exit UNO, and stop any existing background playback. From the cloned source directory, with the model connected or ready to reconnect, explicitly start a transient service:

```bash
systemd-run --user --unit=furyts61-uno-music --collect --working-directory="$PWD" /usr/bin/python3 "$PWD/furyrgb.py" music-session
```

For status and stop:
```bash
systemctl --user status furyts61-uno-music
systemctl --user stop furyts61-uno-music
```

No root, no permanent unit, no login autostart and no keyboard event access. The exclusive device lease prevents racing another UNO session. The worker uses your saved music settings and pauses while the keyboard is absent, subject to the local audio/session permissions. This mode needs real-session testing; use the established detached mode if your systemd audio environment is incompatible.


No device firmware changed. No hardware or real systemd session was tested in this environment.
