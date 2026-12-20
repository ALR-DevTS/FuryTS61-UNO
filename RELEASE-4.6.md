## What's new in 4.6 — Review and privacy

- Extended [static audit](firmware/AUDIT.md): indirect deferred saving, addresses and unknown aliases. The earlier installer compared a complete device readback to the expected image before printing its target hash; this update has no new physical readback. No flash-backed profiles are implemented.
- Diagnostic window opens **only** from the Console button or Advanced menu. `--advanced` enables terminal output only in a console-capable source launch. Legacy startup preference has no effect. Counters display total and last-second separately. The native-mode action queues an exit after an in-progress frame.
- 30 FPS default, 60 recommended, 120 advanced; actual acknowledged changed frames per second are reported. USB reconnect resumes Music; hardware testing remains pending.
- Advanced controls allow reading the current track and RAM artwork cache independently. Turning either artwork or metadata off stops new artwork requests; clearing discards current cache and refreshes if enabled. No on-disk artwork history. Covers exclude low-saturation/dark colors, blend over time, and fall back to the configured manual palette when absent. Audio spectrum mode remains separate.
- FNF audio RGB delay is a saved manual 0–250 ms adjustment of the visual envelope only. It does not measure physical latency or change audio or actual keypresses.
- Advanced → Start music service closes the GUI and requests a transient user-systemd service. Stop music service stops it. No login autostart; reopening UNO takes ownership back. Physical/systemd session testing is pending.
- Optional 5-second Linux evdev event counter requires Gaming consent and stopped Gaming. It is **not USB polling rate**. Compatibility reports contain numeric USB descriptor fields, expected hashes (not a current readback) and current DFU presence; no serials or user paths. JSON import is bounded and validated; imported profiles cannot certify calibration or enable new media access.
- Windows portable workflow builds a windowed app; use source Python for CLI stdout. Windows remains experimental and physically untested.

