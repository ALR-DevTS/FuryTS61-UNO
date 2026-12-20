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
