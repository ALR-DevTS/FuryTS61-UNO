# Stage 1 — experimental HID probe

Historical development stage. The probe retains the original application stack, boot vector and native lighting renderer while adding an identification and low-intensity RGB-write path for testing. The renderer can overwrite colors; this is not a working custom lighting mode.

The Thumb code was emulated with Unicorn. The stock dispatcher and transmission peripheral were intercepted rather than fully emulated. Stage 1 later booted and responded on the reference hardware, but it did not visibly change colors.

The preflight tool sends only information and read commands, checking both private backups and all 32768 bytes in memory. The proposed page addresses are 0x08006000, 0x08005200 and 0x08000200. Reference experimental CRC: 179e2777.

See the [main experimental firmware guide](../README.md), [installation notes](INSTALLATION.md) and `selftest.py` for offline verification. No original firmware image is included. No physical recovery procedure is confirmed.
