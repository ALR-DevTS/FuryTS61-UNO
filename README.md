# FuryTS61 UNO

## ⚠️ Risk warning

**This project is EXPERIMENTAL and unofficial. It is not affiliated with FuryCube.**

- I am not responsible for damage to your keyboard, including rendering it unusable.
- Compatibility with every FuryCube TS61 is not guaranteed. Check first with `lsusb | grep 0603:0061`.
- Use at your own risk. With stock firmware, only native lighting effects work; per-key RGB requires firmware modification.
- Back up your original firmware before making any changes and keep a spare keyboard available.

Independent physical recovery is NOT VERIFIED. This application update does not modify firmware. Windows 11 x64 native support is now physically tested on one TS61/RFG61 by the maintainer; Windows 10 and other units remain unverified.

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

![Control center — screenshot from version 4.6](docs/screenshots/home.png)

*Control center — screenshot from version 4.6*

## Security and antivirus — Windows v4.7

On December 21, 2026, the published `FuryTS61-UNO-Windows-x64.zip` was scanned in VirusTotal.

**Result: 1/65 detections.** SentinelOne (Static ML) reported `Static AI - Suspicious Archive`; the other 64 engines did not flag the archive.

**Potential false positive, not confirmed.** The application uses HIDAPI to communicate with the keyboard and PyInstaller to package the Windows build. These facts do not establish the cause of the detection. The alert is under investigation.

Do not disable your antivirus or bypass security warnings. This scan does not guarantee the absence of malware or vulnerabilities and does not verify firmware safety. Windows 11 x64 native support is now physically tested on one TS61/RFG61 by the maintainer; Windows 10 and other units remain unverified.

[Full VirusTotal report](https://www.virustotal.com/gui/file/50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d)

SHA-256 of the scanned ZIP: `50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d`

<img src="docs/screenshots/virustotal-v4.7.webp" alt="VirusTotal report screenshot — December 21, 2026" width="360">

Per-key RGB lighting controller for the **FuryCube TS61 / RFG61** keyboard on Linux and native Windows 11 x64 support (Windows 10 x64 not physically tested).

**AI-assisted development:** this project was developed collaboratively by its human maintainer with assistance from ChatGPT and Claude (AI-generated and AI-edited code, firmware research, documentation and tests). The maintainer tested the custom firmware and lighting on one physical keyboard. The project is experimental, and AI assistance is not a guarantee of correctness, safety or compatibility.

This is an independent, unofficial project. It is not affiliated with FuryCube, Westberry, OpenRGB, Roblox, OpenAI or Anthropic.

**Warning:** supplied software is provided without warranty. Firmware modifications can render your keyboard unusable; hardware compatibility has only been tested on one unit. Do not flash firmware solely to install this application update.

Check the supported model: `lsusb | grep 0603:0061`. USB ID alone does not establish exact firmware or board revision.

**Firmware changes remain separate.** For actual firmware maintenance, do not attempt firmware maintenance without a manufacturer-documented hardware-specific procedure and independently verified recovery. The setup never flashes.

## Windows native support — physical test

December 21, 2026 — maintainer-reported tests on a Dell Inspiron 14-3467 with Windows 11 and one TS61/RFG61 with compatible firmware: launch, setup, GUI, macros, music visualization, Gaming effects, native effects, per-key painting, key sounds, and both Music and Gaming in the background passed (11/12 checks). Automatic reconnection is pending: disconnecting produced a `read error`. Windows 10, other keyboards, exhaustive effect coverage, FPS and independent recovery are not verified. No firmware change was made for these tests.

**Microsoft Defender SmartScreen:** the portable third-party build triggered “Windows protected your PC” in the maintainer's test. Unknown file or publisher reputation can cause this warning; it does not establish whether the file is malicious or safe. Inspect publisher details, verify the ZIP SHA-256 against the published value and scan with Defender. Do not bypass the warning or disable antivirus while the VirusTotal detection remains unresolved. [Microsoft documentation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

## Release notes

[All releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases) · [Detailed release history (EN/ES/PT-BR)](RELEASE-HISTORY.md)

- Eight built-in keyboard sounds and optional local sound import (see [4.7 release notes](RELEASE-4.7.md)).

## Features

- 61-key painting editor with brush, eraser, eyedropper, fill, gradients, group selection, undo and redo.
- 86 categorized music visualizers with manual or automatic palettes, sensitivity, animation speed and automatic effect cycling.
- 28 Gaming effects reacting to physical TS61 key presses, including five FNF variants with four configurable keys, independent lane colors, and idle brightness.
- Album artwork colors when the current media session exposes a cover; automatic audio-driven colors as a fallback. Works with background music mode too.
- Gaming and music share the configurable hardware FPS target; the UI preview redraws at 10 FPS to reduce rendering load.
- 11 interface themes with preview cards, including Violet, OLED, Light and Retro Blocks.
- English, Spanish and Brazilian Portuguese interface languages, saved in your profile.
- Selectable 10–120 FPS hardware update target. Actual throughput depends on the keyboard and USB acknowledgments; 60/120 FPS are not guaranteed.
- JSON profiles, physical LED map calibration, and built-in keyboard effects.
- Local system-output audio capture through PipeWire/PulseAudio (Linux) or WASAPI loopback (Windows). No microphone capture, recording or external upload.
- Background music and Gaming: close the window while an effect is running, then reopen to resume or stop it from the terminal.
- Now playing: locally displayed track, artist, player and play/pause status from MPRIS or WinRT.
- Fury Strike: original carbon-black and crimson dashboard with side navigation and angular keyboard preview.

## Supported platforms

| Requirement | Details |
|---|---|
| Operating system | Linux (developed for CachyOS/Arch Linux); Windows 11 x64 (native, tested on one unit); Windows 10 x64 (not physically tested) |
| Device | FuryCube TS61/RFG61, USB ID `0603:0061` |
| Firmware | Compatible Stage 2 Hotfix, custom HID protocol `86 54 53 02` |
| UI | Python 3 with Tkinter |
| Audio | Linux: `pactl`, `parec`; Windows: PyAudioWPatch WASAPI loopback |
| Windows HID | hidapi over the built-in Windows HID driver; no driver replacement |

Version 3.5 introduced an **experimental Windows port**. Version 3.8 added background Gaming, a local now-playing panel, and the original Fury Strike dashboard to the shared codebase. It shares the same GUI,
61-key map, 86 visualizers, eleven themes, three languages and existing lighting
protocol. Windows uses HIDAPI and WASAPI loopback instead of Linux hidraw and
PulseAudio. Background playback uses a Windows user-session file-lock handoff.
Version 3.5 was built successfully by GitHub Actions. The new 3.9 modules have offline tests; Windows 11 music, gaming and physical LED output were subsequently tested by the maintainer in v4.7; WinRT artwork and exhaustive coverage remain unverified. The Linux
3.4 background playback feature was tested by the maintainer on CachyOS.

**Stock firmware does not provide the custom protocol required by this application.** Different hardware revisions may share the same model name. Try demo mode first. The [experimental firmware guide](firmware/README.md) is intentionally separate from the application setup. Firmware modification may permanently disable the keyboard.

## Install on Linux

### Arch Linux and CachyOS package

An Arch package recipe for `furyrgb-ts61` is available as a release asset. It installs only the desktop application, its launcher, icon, documentation and a narrowly scoped udev rule. It does **not** install or flash any firmware. Compatible firmware is still required to control physical LEDs, while demo mode works without a keyboard.

**AUR status:** publication is pending. Until the AUR listing is available, download `furyrgb-ts61-aur.zip` from the v4.7 release (when the new assets are published), then build it locally as your normal user:

```bash
sudo pacman -S --needed base-devel
unzip furyrgb-ts61-aur.zip
cd furyrgb-ts61
makepkg -si
furyrgb-ts61 --demo
```

Reconnect the keyboard if you already have compatible firmware, then open FuryTS61 UNO from your applications menu or run `furyrgb-ts61` without sudo.

After the package has actually been published in the AUR, installation will also be possible with `yay -S furyrgb-ts61` or `paru -S furyrgb-ts61`.

### Manual installation

### 1. Download

Download the ZIP from [Releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases), extract it, or clone the repository:

```bash
git clone https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO.git FuryRGB-TS61
cd FuryRGB-TS61
```

### 2. Install dependencies

CachyOS / Arch Linux:

```bash
sudo pacman -S --needed python tk libpulse playerctl python-pillow
```

Debian / Ubuntu (expected equivalents; not tested by this project):

```bash
sudo apt install python3 python3-tk pulseaudio-utils playerctl python3-pil
```

### 3. Set device permissions (hardware mode only)

The base rules target the vendor HID interface 02 of USB device `0603:0061`. They do not grant keyboard event access. Only install the optional Gaming rule if you want reactive key lighting. Do not join the global input group.

```bash
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyts61-uno.rules
sudo udevadm control --reload-rules
```

Optional Gaming permission (separate from RGB; opt in inside UNO as well):

```bash
python3 furyrgb.py udev-rule-gamer | sudo tee /etc/udev/rules.d/71-furyts61-uno-gamer.rules
sudo udevadm control --reload-rules
```

Upgrade: overwrite old combined rules with the base-only rule. To revoke kernel Gaming access, remove the optional rule, reload udev and reconnect; check for old combined rules (including 70-furyrgb.rules and 70-furyrgb-ts61.rules). Turning Gaming off in UNO does not uninstall rules.

Reconnect the keyboard. A local active session is needed for `uaccess`. Do not launch the GUI with sudo: the audio connection belongs to your user session.

### 4. Launch

```bash
python3 furyrgb.py
```

Without compatible firmware or without a keyboard:

```bash
python3 furyrgb.py --demo
```

## Install on Windows

**Native Windows 11 x64 support, physically tested on one keyboard.** Windows 10 x64 is not physically verified. With stock firmware, only native RGB effects are available; compatible custom firmware enables per-key RGB. Firmware flashing is separate and is not supported on Windows. Do not replace the built-in HID driver.

### Portable Windows package

1. Download the Windows x64 ZIP from [Releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases).
2. Extract the entire ZIP and keep the `_internal` folder next to the executable.
3. Open `FuryTS61-UNO.exe`. No PowerShell commands or administrator permissions are needed for normal use.

### Firmware — Fury Assistent (development version)

The three former PowerShell commands were launch and diagnostic commands, not firmware installers. The new source setup offers Fury Assistent when only native effects are confirmed. On Linux, the terminal assistant delegates to the existing staged installers and preserves all manual confirmations. Close UNO and its background effects first; launch from the full repository root:

```bash
python3 fury_assistent.py
```

Read the [firmware guide and manual commands](firmware/README.md) first. The tool requires two exact stock backups, checks device identity, verifies every stage, and stops on errors. Physical recovery is not verified. Windows flashing is not implemented; the Windows assistant only displays guidance. The new assistant has not been tested against physical hardware and is not present in the previously published v4.7 ZIP.

### Run from source

Install 64-bit Python 3.12 with Tcl/Tk (from python.org), clone or extract this
repository, then open PowerShell in its directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\.venv\Scripts\python.exe furyrgb.py --demo
.\.venv\Scripts\python.exe furyrgb.py device-info
.\.venv\Scripts\python.exe furyrgb.py
```

Alternatively, run `install-windows.cmd` once and then `launch-windows.cmd`. No Linux udev rule is required. Use the existing compatible firmware; stop if the
application reports an unexpected HID response. Windows profiles and user-local
playback state are stored beneath `%LOCALAPPDATA%\FuryRGB`.

The portable executable can query or stop background playback using:

```powershell
.\FuryTS61-UNO.exe music-status
.\FuryTS61-UNO.exe music-stop
```

For source use, prefix the corresponding commands with
`.\.venv\Scripts\python.exe furyrgb.py`. WASAPI captures only the default
speakers' loopback, not a microphone. Stop and restart the effect after changing
the default output device. FPS on actual Windows hardware is not yet measured.

## Use

**Language:** choose English, Español or Português (Brasil) in the Language menu. On the first launch, Spanish or Portuguese is selected from the operating-system locale where applicable; otherwise English is used. The choice is saved and the application restarts to apply it. System-native dialogs may follow the operating system's own language.

**Appearance:** click Theme or choose Theme → Choose theme… to see all eleven previews. Apply the selected theme. **Fury Command** is the new default; previous themes remain available. The UI restarts; changing appearance does not change physical LED colors. Retro Blocks is an original blocky, classic-game-inspired interface with beveled buttons and square corners, not an official Roblox theme.

**Painting:** choose a color, click or drag over keys, or use Ctrl/Shift to select multiple keys. Paint selection or Apply to keyboard. Ctrl+Z and Ctrl+Y undo and redo. Brightness is scaled by the host.

**Calibration:** the starting map is a reference, not a confirmed physical map for every unit. Select a physical key, test LED indices 0–115 and assign the matching index. Existing assignments are swapped. The 116 internal slots do not imply 116 physical LEDs.

**Music:** choose an effect, colors, maximum FPS, sensitivity and speed, then click Start. Effects use estimates of bass, midrange and treble, not a full FFT or exact BPM detection. Stop and restart when changing audio output. Stop restores the editor design. Changing theme or language stops the visualizer; the app requests confirmation when applicable. The language selection does not alter the firmware. Legacy experimental installer prompts remain unchanged to preserve their tested confirmation flow.

### Gaming (3.9)

Open Gaming, choose an effect, configure its two colors, fade duration, ambient
editor background and FPS, then click Start. Minimize the window while playing.
Stop returns to the editor. With **Keep Gaming on window close** selected (default), closing normally hands off to the background worker. Uncheck it to release input on close. Demo mode reacts to clicks on the keyboard
preview only. Physical position mapping is ANSI, not OS keyboard layout. Fn
and firmware-only shortcuts may not emit a host key event. The LED map may need
calibration on individual units.

Choose **Customize FNF** to select four distinct physical keys (D/F/J/K, A/S/K/L,
Z/X/N/M presets or your own), select each lane's color, and set idle brightness.
Choose FNF, FNF Waves, FNF Columns, FNF Chord Glow or FNF Music. The latter
pulses to system audio; chord glow reacts to overlapping key presses, not game
scores. Customization affects lighting only, never the game's bindings.
Save/load profiles to preserve the FNF configuration. To use lane colors
exactly, leave the Gaming color source on Manual.

Linux reads only TS61 keyboard event devices. Windows uses Raw Input and filters
device names to USB VID 0603/PID 0061 before interpreting keyboard scan codes.
Only short-lived LED indices are held in memory for animation. No key text,
keypress history, audio recordings, network telemetry or keyboard input injection.
No input access is requested until the user starts Gaming. Stop releases it; a normal close transfers it to the worker only when background Gaming is enabled. No microphone or global keyboard hook.

### Automatic song colors (3.9)

In Music or Gaming → Color source:

- Manual: your existing four colors or a preset palette.
- Audio-driven colors: the dominant bass/mid/treble balance determines a smooth
  four-color palette; this is a visual interpretation, not actual cover art.
- Album artwork: extracts four dominant colors from the playing track's cover,
  with automatic audio-driven fallback if no artwork is available.
- Artwork + rhythm: dynamically blends the extracted cover colors using the
  relative bass, mid and treble energy; when artwork is absent the spectrum
  drives the colors. In Gaming automatic colors replace the manual lane or
  accent palette. FNF Music also reacts to audio loudness with manual colors.
  Manual lane colors are preserved when switching sources.

On Linux, artwork requires `playerctl` (MPRIS) and Pillow. FuryTS61 UNO accepts local
artwork files and HTTPS artwork URLs only from an allowlist of common music and
video CDNs; it does not send audio or track metadata to any search service.
On Windows, WinRT's system media session supplies the thumbnail; the portable
build includes the necessary projections and Pillow. Players must expose media
metadata; not every song, browser or game does. Colors are recalculated in the
background worker too. Music always works with the existing manual presets if
these optional metadata providers are unavailable.

### Now playing
The top panel shows the currently playing (or paused) media session, when exposed
by the player. It updates about every 1–2 seconds, independent of the lighting
mode. On Linux install `playerctl`; on Windows the WinRT projections are included
in the build. It does not identify songs from audio, access listening history,
send track details anywhere, or save them to profiles. If no supported media
session is available, the panel shows no media detected; the audio effects still work.

### Music and Gaming in the background

In the Music tab, leave **Keep playing when window closes** enabled (the default).
In Gaming, leave **Keep Gaming on window close** enabled and start a reactive effect.
Start the selected effect, then close the window normally. A detached, unprivileged process
takes over the keyboard and, when needed, the output audio monitor; it uses the current effect, colors,
brightness, sensitivity, animation speed, FPS target, automatic cycling, and color-source settings.
There may be a brief interruption while input, audio and HID are transferred. Gaming preserves its lane configuration; it does not persist recent key events. No
preview window or Tk event loop runs in the background.

Reopen FuryTS61 UNO to resume control automatically; click Stop to restore the editor
colors, or continue with a different effect. Reopening also transfers
the audio connection, so it may briefly interrupt the effect. Disable the checkbox
to end the chosen effect when the window closes. Demo mode never launches a background
worker.

If the application is installed as an Arch package, inspect or stop the background
visualizer without opening the window:

```bash
furyrgb-ts61 playback-status
furyrgb-ts61 playback-stop
```

For a manual installation, use `python3 furyrgb.py playback-status` or
`python3 furyrgb.py playback-stop` (the old music-status/music-stop aliases work too) from the project directory. Background playback uses
the same local output monitor as the GUI, does not record audio, and does not start
automatically on login or survive reboot. Disconnecting the keyboard ends the background worker. Losing audio ends the music visualizer; Gaming continues with no audio-driven pulses or spectrum updates. reopening the application or checking its status
allows troubleshooting. No firmware changes are required for this update.

Profiles are stored in `~/.config/furyrgb/studio.json` or `$XDG_CONFIG_HOME/furyrgb/studio.json` on Linux, and `%LOCALAPPDATA%\FuryRGB\studio.json` on Windows. Export/import is supported. The app keeps the original internal identifiers for compatibility with older profiles, even when interface labels are translated. Custom colors are volatile; native mode returns after the keyboard restarts. Use Native mode to switch back without restarting.

## Optional Linux systemd user session (music only)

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

## Optional macro setup

RGB features do not require the optional macro dependency or virtual input permission. Linux uses [uinput](https://kernel.org/doc/html/latest/input/uinput.html) via python-evdev. On Arch/CachyOS, if you choose to enable this feature:

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

This grants **your user** access to the virtual input device for the current device lifetime; other processes running as your user can also use it. Do not execute UNO as root. Stop macros and close the app before revoking the temporary grant with `sudo setfacl -x "u:$USER" /dev/uinput`. The ACL may disappear on reboot or device recreation. On Windows the app uses the standard [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) API without elevation; protected applications may reject it. There is no bypass. Basic macro input worked in the maintainer's Windows 11 test; comprehensive input testing remains pending.

**Use:** Open Macros & AFK, choose WASD, press Start, confirm and switch to an allowed target within three seconds. To stop, return to UNO, click Stop, or close it normally. A forcibly terminated Windows process may not release a synthetic held key; use normal Stop/Close. Only RGB playback remains eligible for background worker mode.

## Troubleshooting

- **Keyboard not detected:** run `lsusb -d 0603:0061` on Linux or `FuryTS61-UNO.exe device-info` on Windows, connect only one RFG61 and reopen the app.
- **Permission denied:** on Linux install the udev rule, reconnect and use an active local session. On Windows close other keyboard-control utilities and reconnect; do not replace the HID driver.
- **Custom mode rejected:** confirm the compatible Stage 2 Hotfix is installed. Never try random commands.
- **No audio:** on Linux check `pactl get-default-sink` and `pactl list short sources`; on Windows ensure the default output is active and restart the visualizer.
- **Gaming has no response:** on Linux reinstall the model-specific udev rule and reconnect; on Windows make sure a wired TS61/RFG61 is connected. The app only processes this model. Do not run as administrator/root or enable global input access.
- **No cover art:** install playerctl and Pillow on Linux or use the Windows bundle. Check that the player exposes a playing media session. Audio-driven fallback is expected when it does not.
- **Wrong LED positions:** calibrate the map; do not reflash to fix mapping.
- **Lower actual FPS:** USB acknowledgments and hardware performance limit throughput; try 30 FPS.

## Development and tests

```bash
python3 -m py_compile furyrgb.py i18n.py
python3 test_studio.py
python3 test_themes.py
python3 test_i18n.py
python3 test_background.py
python3 test_now_playing.py
python3 test_windows_backend.py
```

The tests cover the simulated HID protocol, frame construction, theme palettes, language mappings and detached worker handoff/stop using a fake audio reader and keyboard. Windows adapter tests verify vendor-interface selection, report framing, protocol checks, loopback-only capture, and teardown with simulated dependencies. The original custom protocol worked on one physical device. The maintainer subsequently verified the v4.7 Windows UI on a real display and keyboard; the development environment itself has no physical keyboard. Please report issues with the version, operating system, USB ID, firmware stage and non-sensitive error logs. Do not upload private firmware dumps.

## Project layout

- `furyrgb.py`: desktop application, shared protocol and Linux adapters.
- `windows_backend.py`: Windows HIDAPI and WASAPI adapters.
- `requirements-windows.txt`: Windows source dependencies.
- `.github/workflows/windows-build.yml`: reproducible Windows-runner portable build.
- `now_playing.py`: local metadata-only media-session reader.
- `i18n.py`: display translations; contribution-ready string tables.
- `test_studio.py`, `test_themes.py`, `test_i18n.py`, `test_background.py`, `test_windows_backend.py`: offline tests.
- `assets/logo.png`: maintainer-provided original wordmark.
- `firmware/`: experimental firmware tools and separate documentation.

## License

The project's original source code is released under the [MIT License](LICENSE). It does not grant any rights to proprietary vendor firmware, third-party code, device backups or trademarks. No proprietary firmware images or private device backups are distributed. Users must keep their own backups private. The project wordmark is supplied as part of FuryTS61 UNO; it is not licensed as software under MIT.

## Contributing

Bug reports, translations, hardware compatibility reports and reviewed code contributions are welcome. Please disclose substantial AI assistance in contributions, test changes where possible, and never share private firmware dumps, passwords or access tokens. Firmware tools are experimental and must be kept separate from ordinary application installation.
