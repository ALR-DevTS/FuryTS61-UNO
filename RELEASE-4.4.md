## What's new in 4.4 — Hardware setup and diagnostics

- Setup reads the native status first, then checks the custom RGB protocol using read-only HID requests. A valid response confirms protocol compatibility, **not** an exact firmware hash. If custom compatibility cannot be confirmed, only native effects are enabled. No firmware flashing, backup extraction or writes to flash are offered in setup.
- Linux permissions are separated: rule 1 identifies the USB HID device, rule 2 grants the active session access to its vendor RGB interface, and optional rule 3 grants access to TS61 keyboard events for Gaming. Setup explains and copies only explicitly approved commands; it never runs sudo. Windows uses its existing HID driver. Gaming additionally requires explicit consent within the app, including for background playback.
- Open **Advanced → Guided calibration** to test one dim LED at a time (0–115) and confirm its physical key. Confirm all 61 keys before saving; cancellation preserves the previous mapping. The calibrated status is based on user confirmation, not automatic physical detection. Never calibrate in demo expecting a real device.
- Open **Advanced → Diagnostic console**, or launch with `python3 furyrgb.py --advanced` to also see the current process's diagnostic trace on stdout. It is a read-only, bounded in-memory trace of instrumented commands, HID headers and operation results, not a shell or complete system/worker log. No key values, passwords, macro contents or media metadata are recorded by the console.
- Existing profiles are preserved. Upgrading from 4.3 presents the revised setup once. Use Help → Restart initial setup to revisit it.

**Firmware changes remain separate.** For actual firmware maintenance, use the separate repository firmware guide only after independently checking hardware revision, backup integrity and recovery. The setup never flashes.


Offline verification only; physical hardware, Windows build and graphical-session tests are pending.
