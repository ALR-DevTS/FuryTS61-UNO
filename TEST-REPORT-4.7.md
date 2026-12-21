# 4.7 Verification report

## Verified offline on Linux

- Python syntax compilation for application source.
- All 16 non-GUI test scripts passed: background, color wheel, dashboard, hardware setup, i18n, key sounds, macros, now playing, reactive, review46, safety45, smoothing, startup setup, studio, themes and Windows backend.
- 8 distinct synthesized PCM presets, bounded clip length and peak, volume limits, 4-channel mixer configuration (mock), rapid-trigger throttling, explicit start/stop, Gamer listener sharing, simulated unplug cleanup, invalid/oversized import rejection.
- Actual FFmpeg decoding of temporary WAV, MP3, OGG, Opus, FLAC, AIFF, M4A, AAC, WMA, WebM, CAF and AU files. Encoder availability and specific format support vary by installation.
- Risk text contains the model check and all four required bullets in the three app languages. README and website contain the corresponding translations.
- Firmware directory compared against 4.6, unchanged. No connected keyboard was written, flashed or read back.

## Not verified here

- Physical TS61 input, sound output, playback latency, physical disconnect/reconnect or actual Linux permission setup.
- GUI rendering/interactions on a display (no Xvfb available in this environment).
- Real pygame/SDL output and real SoundFile fallback (these optional packages are absent in the test environment).
- Windows executable compilation and physical Windows audio/HID behavior. The GitHub Actions workflow is prepared, not run.
- Arch makepkg installation and AUR publication. Recipe checksums are calculated from the delivered release files, not a remote release.
- Physical bootloader recovery or any new firmware claim.

A release candidate should be tried on the maintainer's Linux TS61, then built and tested on Windows before wider publication.


## Physical Windows 11 validation — 2026-12-21 (maintainer report)

December 21, 2026 — maintainer-reported tests on a Dell Inspiron 14-3467 with Windows 11 and one TS61/RFG61 with compatible firmware: launch, setup, GUI, macros, music visualization, Gaming effects, native effects, per-key painting, key sounds, and both Music and Gaming in the background passed (11/12 checks). Automatic reconnection is pending: disconnecting produced a `read error`. Windows 10, other keyboards, exhaustive effect coverage, FPS and independent recovery are not verified. No firmware change was made for these tests.

**Microsoft Defender SmartScreen:** the portable third-party build triggered “Windows protected your PC” in the maintainer's test. Unknown file or publisher reputation can cause this warning; it does not establish whether the file is malicious or safe. Inspect publisher details, verify the ZIP SHA-256 against the published value and scan with Defender. Do not bypass the warning or disable antivirus while the VirusTotal detection remains unresolved. [Microsoft documentation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

This addendum records a subsequent test; original offline results above are retained as historical context.
