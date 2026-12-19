# FuryRGB TS61

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

Per-key RGB lighting controller for the **FuryCube TS61 / RFG61** keyboard on Linux and experimental Windows 10/11 (x64) support.

**AI-assisted development:** this project was developed collaboratively by its human maintainer with assistance from ChatGPT and Claude (AI-generated and AI-edited code, firmware research, documentation and tests). The maintainer tested the custom firmware and lighting on one physical keyboard. The project is experimental, and AI assistance is not a guarantee of correctness, safety or compatibility.

This is an independent, unofficial project. It is not affiliated with FuryCube, Westberry, OpenRGB, Roblox, OpenAI or Anthropic.

## Features

- 61-key painting editor with brush, eraser, eyedropper, fill, gradients, group selection, undo and redo.
- 64 categorized music visualizers with configurable audio palettes, sensitivity, animation speed and automatic effect cycling.
- 9 interface themes with preview cards, including Violet, OLED, Light and Retro Blocks.
- English, Spanish and Brazilian Portuguese interface languages, saved in your profile.
- Selectable 10–120 FPS hardware update target. Actual throughput depends on the keyboard and USB acknowledgments; 60/120 FPS are not guaranteed.
- JSON profiles, physical LED map calibration, and built-in keyboard effects.
- Local system-output audio capture through PipeWire/PulseAudio (Linux) or WASAPI loopback (Windows). No microphone capture, recording or external upload.
- Background music playback: close the window while the visualizer is running, then reopen to resume control or stop playback from the terminal.

## Supported platforms

| Requirement | Details |
|---|---|
| Operating system | Linux (developed for CachyOS/Arch Linux); Windows 10/11 x64 (experimental, hardware validation pending) |
| Device | FuryCube TS61/RFG61, USB ID `0603:0061` |
| Firmware | Compatible Stage 2 Hotfix, custom HID protocol `86 54 53 02` |
| UI | Python 3 with Tkinter |
| Audio | Linux: `pactl`, `parec`; Windows: PyAudioWPatch WASAPI loopback |
| Windows HID | hidapi over the built-in Windows HID driver; no driver replacement |

Version 3.5 introduces an **experimental Windows port**. It shares the same GUI,
61-key map, 64 visualizers, nine themes, three languages and existing lighting
protocol. Windows uses HIDAPI and WASAPI loopback instead of Linux hidraw and
PulseAudio. Background playback uses a Windows user-session file-lock handoff.
The adapters have passed mock tests; the physical Windows keyboard, audio
capture, and compiled Windows executable still require real testing. The Linux
3.4 background playback feature was tested by the maintainer on CachyOS.

**Stock firmware does not provide the custom protocol required by this application.** Different hardware revisions may share the same model name. Try demo mode first. The [experimental firmware guide](firmware/README.md) is intentionally separate from the application setup. Firmware modification may permanently disable the keyboard.

## Install on Linux

### Arch Linux and CachyOS package

An Arch package recipe for `furyrgb-ts61` is available as a release asset. It installs only the desktop application, its launcher, icon, documentation and a narrowly scoped udev rule. It does **not** install or flash any firmware. Compatible firmware is still required to control physical LEDs, while demo mode works without a keyboard.

**AUR status:** publication is pending. Until the AUR listing is available, download `furyrgb-ts61-aur.zip` from the v3.5 release (when the new assets are published), then build it locally as your normal user:

```bash
sudo pacman -S --needed base-devel
unzip furyrgb-ts61-aur.zip
cd furyrgb-ts61
makepkg -si
furyrgb-ts61 --demo
```

Reconnect the keyboard if you already have compatible firmware, then open FuryRGB TS61 from your applications menu or run `furyrgb-ts61` without sudo.

After the package has actually been published in the AUR, installation will also be possible with `yay -S furyrgb-ts61` or `paru -S furyrgb-ts61`.

### Manual installation

### 1. Download

Download the ZIP from [Releases](https://github.com/amirlopezrodriguezchristian-commits/FuryRGB-TS61/releases), extract it, or clone the repository:

```bash
git clone https://github.com/amirlopezrodriguezchristian-commits/FuryRGB-TS61.git
cd FuryRGB-TS61
```

### 2. Install dependencies

CachyOS / Arch Linux:

```bash
sudo pacman -S --needed python tk libpulse
```

Debian / Ubuntu (expected equivalents; not tested by this project):

```bash
sudo apt install python3 python3-tk pulseaudio-utils
```

### 3. Set device permissions (hardware mode only)

The rule targets the vendor HID interface 02 of USB device `0603:0061`.

```bash
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyrgb.rules
sudo udevadm control --reload-rules
```

Reconnect the keyboard. A local active session is needed for `uaccess`. Do not launch the GUI with sudo: the audio connection belongs to your user session.

### 4. Launch

```bash
python3 furyrgb.py
```

Without compatible firmware or without a keyboard:

```bash
python3 furyrgb.py --demo
```

## Install on Windows (experimental)

**Windows 10/11 x64 with compatible custom firmware already installed.**
Firmware flashing from Windows is not part of this port. Do not replace the
keyboard driver with WinUSB or Zadig. No administrator privileges are needed for
ordinary application operation.

### Portable Windows package

A GitHub Actions workflow (`windows-build.yml`) builds a portable x64 ZIP on a
Windows runner. Once a build has completed, download the artifact from the
repository's Actions page or a verified release asset. Extract the complete ZIP
and run `FuryRGB.exe` inside the extracted folder. Keep the companion
`_internal` directory next to the executable. The console-enabled executable
supports both the GUI and diagnostic commands.

Use PowerShell in that folder:

```powershell
.\FuryRGB.exe --demo
.\FuryRGB.exe device-info
.\FuryRGB.exe
```

The device-info command lists matching vendor HID interfaces without opening or
writing to the keyboard. A single interface is expected. If none or multiple are
found, report the diagnostic result rather than experimenting with drivers.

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
.\FuryRGB.exe music-status
.\FuryRGB.exe music-stop
```

For source use, prefix the corresponding commands with
`.\.venv\Scripts\python.exe furyrgb.py`. WASAPI captures only the default
speakers' loopback, not a microphone. Stop and restart the effect after changing
the default output device. FPS on actual Windows hardware is not yet measured.

## Use

**Language:** choose English, Español or Português (Brasil) in the Language menu. On the first launch, Spanish or Portuguese is selected from the operating-system locale where applicable; otherwise English is used. The choice is saved and the application restarts to apply it. System-native dialogs may follow the operating system's own language.

**Appearance:** click Theme or choose Theme → Choose theme… to see all nine previews. Apply the selected theme. The UI restarts; changing appearance does not change physical LED colors. Retro Blocks is an original blocky, classic-game-inspired interface with beveled buttons and square corners, not an official Roblox theme.

**Painting:** choose a color, click or drag over keys, or use Ctrl/Shift to select multiple keys. Paint selection or Apply to keyboard. Ctrl+Z and Ctrl+Y undo and redo. Brightness is scaled by the host.

**Calibration:** the starting map is a reference, not a confirmed physical map for every unit. Select a physical key, test LED indices 0–115 and assign the matching index. Existing assignments are swapped. The 116 internal slots do not imply 116 physical LEDs.

**Music:** choose an effect, colors, maximum FPS, sensitivity and speed, then click Start. Effects use estimates of bass, midrange and treble, not a full FFT or exact BPM detection. Stop and restart when changing audio output. Stop restores the editor design. Changing theme or language stops the visualizer; the app requests confirmation when applicable. The language selection does not alter the firmware. Legacy experimental installer prompts remain unchanged to preserve their tested confirmation flow.

### Music in the background

In the Music tab, leave **Keep playing when window closes** enabled (the default).
Start a visualizer, then close the window normally. A detached, unprivileged process
takes over the audio-output monitor and keyboard; it uses the current effect, colors,
brightness, sensitivity, animation speed, FPS target, and automatic cycling settings.
There may be a brief interruption while the audio connection is transferred. No
preview window or Tk event loop runs in the background.

Reopen FuryRGB to resume control automatically; click Stop to restore the editor
colors, or continue the visualizer with a different effect. Reopening also transfers
the audio connection, so it may briefly interrupt the effect. Disable the checkbox
to end music playback when the window closes. Demo mode never launches a background
worker.

If the application is installed as an Arch package, inspect or stop the background
visualizer without opening the window:

```bash
furyrgb-ts61 music-status
furyrgb-ts61 music-stop
```

For a manual installation, use `python3 furyrgb.py music-status` or
`python3 furyrgb.py music-stop` from the project directory. Background playback uses
the same local output monitor as the GUI, does not record audio, and does not start
automatically on login or survive reboot. Disconnecting the keyboard or losing audio
capture ends the background worker; reopening the application or checking its status
allows troubleshooting. No firmware changes are required for this update.

Profiles are stored in `~/.config/furyrgb/studio.json` or `$XDG_CONFIG_HOME/furyrgb/studio.json` on Linux, and `%LOCALAPPDATA%\FuryRGB\studio.json` on Windows. Export/import is supported. The app keeps the original internal identifiers for compatibility with older profiles, even when interface labels are translated. Custom colors are volatile; native mode returns after the keyboard restarts. Use Native mode to switch back without restarting.

## Troubleshooting

- **Keyboard not detected:** run `lsusb -d 0603:0061` on Linux or `FuryRGB.exe device-info` on Windows, connect only one RFG61 and reopen the app.
- **Permission denied:** on Linux install the udev rule, reconnect and use an active local session. On Windows close other keyboard-control utilities and reconnect; do not replace the HID driver.
- **Custom mode rejected:** confirm the compatible Stage 2 Hotfix is installed. Never try random commands.
- **No audio:** on Linux check `pactl get-default-sink` and `pactl list short sources`; on Windows ensure the default output is active and restart the visualizer.
- **Wrong LED positions:** calibrate the map; do not reflash to fix mapping.
- **Lower actual FPS:** USB acknowledgments and hardware performance limit throughput; try 30 FPS.

## Development and tests

```bash
python3 -m py_compile furyrgb.py i18n.py
python3 test_studio.py
python3 test_themes.py
python3 test_i18n.py
python3 test_background.py
python3 test_windows_backend.py
```

The tests cover the simulated HID protocol, frame construction, theme palettes, language mappings and detached worker handoff/stop using a fake audio reader and keyboard. Windows adapter tests verify vendor-interface selection, report framing, protocol checks, loopback-only capture, and teardown with simulated dependencies. The original custom protocol worked on one physical device. The latest UI has not been verified on a real display or keyboard in the development environment. Please report issues with the version, operating system, USB ID, firmware stage and non-sensitive error logs. Do not upload private firmware dumps.

## Project layout

- `furyrgb.py`: desktop application, shared protocol and Linux adapters.
- `windows_backend.py`: Windows HIDAPI and WASAPI adapters.
- `requirements-windows.txt`: Windows source dependencies.
- `.github/workflows/windows-build.yml`: reproducible Windows-runner portable build.
- `i18n.py`: display translations; contribution-ready string tables.
- `test_studio.py`, `test_themes.py`, `test_i18n.py`, `test_background.py`, `test_windows_backend.py`: offline tests.
- `assets/logo.png`: maintainer-provided original wordmark.
- `firmware/`: experimental firmware tools and separate documentation.

## License

The project's original source code is released under the [MIT License](LICENSE). It does not grant any rights to proprietary vendor firmware, third-party code, device backups or trademarks. No proprietary firmware images or private device backups are distributed. Users must keep their own backups private. The project wordmark is supplied as part of FuryRGB TS61; it is not licensed as software under MIT.

## Contributing

Bug reports, translations, hardware compatibility reports and reviewed code contributions are welcome. Please disclose substantial AI assistance in contributions, test changes where possible, and never share private firmware dumps, passwords or access tokens. Firmware tools are experimental and must be kept separate from ordinary application installation.
