# FuryTS61 UNO

## ⚠️ Risk warning

**This project is EXPERIMENTAL and unofficial. It is not affiliated with FuryCube.**

- I am not responsible for damage to your keyboard, including rendering it unusable.
- Compatibility with every FuryCube TS61 is not guaranteed. Check first with `lsusb | grep 0603:0061`.
- Use at your own risk. With stock firmware, only native lighting effects work; per-key RGB requires firmware modification.
- Back up your original firmware before making any changes and keep a spare keyboard available.

Independent physical recovery is NOT VERIFIED. This application update does not modify firmware. Windows is experimental and has not been tested on physical hardware.

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

![Control center — screenshot from version 4.6](docs/screenshots/home.png)

*Control center — screenshot from version 4.6*

## Security and antivirus — Windows v4.7

On December 21, 2026, the published `FuryTS61-UNO-Windows-x64.zip` was scanned in VirusTotal.

**Result: 1/65 detections.** SentinelOne (Static ML) reported `Static AI - Suspicious Archive`; the other 64 engines did not flag the archive.

**Potential false positive, not confirmed.** The application uses HIDAPI to communicate with the keyboard and PyInstaller to package the Windows build. These facts do not establish the cause of the detection. The alert is under investigation.

Do not disable your antivirus or bypass security warnings. This scan does not guarantee the absence of malware or vulnerabilities and does not verify firmware safety. Windows remains experimental and physical hardware compatibility is not yet verified.

[Full VirusTotal report](https://www.virustotal.com/gui/file/50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d)

SHA-256 of the scanned ZIP: `50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d`

<img src="docs/screenshots/virustotal-v4.7.webp" alt="VirusTotal report screenshot — December 21, 2026" width="360">

## What's new in 4.7 — Keyboard sounds

- **Keyboard → Keyboard sounds**: eight original built-in sounds, including a cartoon fart, mechanical click, pop, bell, retro beep, bubble, laser and soft key.
- Import a local audio file, preview it, adjust volume and explicitly enable sound for physical TS61 key presses. Stop it from the same dialog; sounds stop on exit or disconnect. No sound is enabled by default and no new keyboard event permission is installed automatically.
- Audio import: WAV, MP3, OGG, Opus, FLAC, AIFF and other formats supported by SoundFile; optional FFmpeg expands support to M4A, AAC, WMA, WebM, CAF and more. Actual formats depend on the installed decoder. Clips are limited to three seconds in memory; no song, key or clip history is saved.
- Linux sound output requires pygame. For Arch/CachyOS install optional dependencies with `sudo pacman -S --needed python-pygame python-soundfile ffmpeg`. Windows source installation includes pygame and SoundFile; FFmpeg is optional on PATH. Windows hardware and portable audio output remain untested.
- Sounds are independent of RGB firmware and work with stock firmware when model-specific key input is available. Updated risk consent is required once in English, Spanish or Brazilian Portuguese.

## What's new in 4.6 — Review and privacy

- Extended [static audit](firmware/AUDIT.md): indirect deferred saving, addresses and unknown aliases. The earlier installer compared a complete device readback to the expected image before printing its target hash; this update has no new physical readback. No flash-backed profiles are implemented.
- Diagnostic window opens **only** from the Console button or Advanced menu. `--advanced` enables terminal output only in a console-capable source launch. Legacy startup preference has no effect. Counters display total and last-second separately. The native-mode action queues an exit after an in-progress frame.
- 30 FPS default, 60 recommended, 120 advanced; actual acknowledged changed frames per second are reported. USB reconnect resumes Music; hardware testing remains pending.
- Advanced controls allow reading the current track and RAM artwork cache independently. Turning either artwork or metadata off stops new artwork requests; clearing discards current cache and refreshes if enabled. No on-disk artwork history. Covers exclude low-saturation/dark colors, blend over time, and fall back to the configured manual palette when absent. Audio spectrum mode remains separate.
- FNF audio RGB delay is a saved manual 0–250 ms adjustment of the visual envelope only. It does not measure physical latency or change audio or actual keypresses.
- Advanced → Start music service closes the GUI and requests a transient user-systemd service. Stop music service stops it. No login autostart; reopening UNO takes ownership back. Physical/systemd session testing is pending.
- Optional 5-second Linux evdev event counter requires Gaming consent and stopped Gaming. It is **not USB polling rate**. Compatibility reports contain numeric USB descriptor fields, expected hashes (not a current readback) and current DFU presence; no serials or user paths. JSON import is bounded and validated; imported profiles cannot certify calibration or enable new media access.
- Windows portable workflow builds a windowed app; use source Python for CLI stdout. Windows remains experimental and physically untested.



Per-key RGB lighting controller for the **FuryCube TS61 / RFG61** keyboard on Linux and experimental Windows 10/11 (x64) support.

**AI-assisted development:** this project was developed collaboratively by its human maintainer with assistance from ChatGPT and Claude (AI-generated and AI-edited code, firmware research, documentation and tests). The maintainer tested the custom firmware and lighting on one physical keyboard. The project is experimental, and AI assistance is not a guarantee of correctness, safety or compatibility.

This is an independent, unofficial project. It is not affiliated with FuryCube, Westberry, OpenRGB, Roblox, OpenAI or Anthropic.

**Warning:** supplied software is provided without warranty. Firmware modifications can render your keyboard unusable; hardware compatibility has only been tested on one unit. Do not flash firmware solely to install this application update.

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

## What's new in 4.4 — Hardware setup and diagnostics

- Setup reads the native status first, then checks the custom RGB protocol using read-only HID requests. A valid response confirms protocol compatibility, **not** an exact firmware hash. If custom compatibility cannot be confirmed, only native effects are enabled. No firmware flashing, backup extraction or writes to flash are offered in setup.
- Linux permissions are separated: rule 1 identifies the USB HID device, rule 2 grants the active session access to its vendor RGB interface, and optional rule 3 grants access to TS61 keyboard events for Gaming. Setup explains and copies only explicitly approved commands; it never runs sudo. Windows uses its existing HID driver. Gaming additionally requires explicit consent within the app, including for background playback.
- Open **Advanced → Guided calibration** to test one dim LED at a time (0–115) and confirm its physical key. Confirm all 61 keys before saving; cancellation preserves the previous mapping. The calibrated status is based on user confirmation, not automatic physical detection. Never calibrate in demo expecting a real device.
- Open **Advanced → Diagnostic console**, or launch the source with `python3 furyrgb.py --advanced` to see the current process's diagnostic trace on stdout. It is a read-only, bounded in-memory trace of instrumented commands, HID headers and operation results, not a shell or complete system/worker log. No key values, passwords, macro contents or media metadata are recorded by the console.
- Existing profiles are preserved. Upgrading from 4.3 presents the revised setup once. Use Help → Restart initial setup to revisit it.

**Firmware changes remain separate.** For actual firmware maintenance, do not attempt firmware maintenance without a manufacturer-documented hardware-specific procedure and independently verified recovery. The setup never flashes.

## What's new in 4.3

- First-run setup: an explicit unofficial-project, AI assistance and firmware-risk notice, with a required acknowledgement before the main UI opens. Choose English, Spanish or Brazilian Portuguese, one of 11 themes, and white/orange or black/red keyboard artwork.
- The welcome screen shows a short eased animation after saving. Setup does not reappear on ordinary launches. Choose **Restart initial setup** on Home or in Help to repeat it without erasing RGB mappings, macros or profiles. Closing setup before accepting does not activate keyboard control.
- Home can change the static keyboard illustration without changing physical lighting. Both transparent device images are based on supplied photos (AI-assisted cutouts); they are not live RGB previews.
- USB presence is checked separately from protocol compatibility; disconnected devices display a warning. Attach a compatible keyboard and use Connect to verify the custom protocol.
- Player-provided album covers now display next to the current song. Linux uses MPRIS/playerctl, Windows uses WinRT thumbnails. Images are bounded, cached in memory, and never recorded or uploaded. Only local art or the existing supported artwork URLs are used; not every player exposes artwork.
- Macros and RGB remain available on both platform backends. Actual Windows keyboard and media sessions still need hardware testing; no firmware changes.

## What's new in 4.2

- **FuryTS61 UNO** is the new display name of FuryRGB TS61. The repository URL, Linux launcher, and profile/runtime storage paths are unchanged for compatibility.
- **Macros & AFK** offers an explicitly started local key sequencer. Choose the WASD repeat preset or enter a sequence such as `CTRL+SHIFT+S, ENTER`. Set key hold time, interval, and one-shot or repeat. Press Stop or return to the UNO window to cancel; normal app closure also stops playback. No macro runs at startup or in the background after closing the app.
- All macro settings are saved in the profile. Demo mode never sends real keystrokes. Use only in applications where automation is allowed. No firmware changes.

### Optional macro setup

RGB features do not require the optional macro dependency or virtual input permission. Linux uses [uinput](https://kernel.org/doc/html/latest/input/uinput.html) via python-evdev. On Arch/CachyOS, if you choose to enable this feature:

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

This grants **your user** access to the virtual input device for the current device lifetime; other processes running as your user can also use it. Do not execute UNO as root. Stop macros and close the app before revoking the temporary grant with `sudo setfacl -x "u:$USER" /dev/uinput`. The ACL may disappear on reboot or device recreation. On Windows the app uses the standard [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) API without elevation; protected applications may reject it. There is no bypass. Windows and genuine input on both platforms still require physical-session testing.

**Use:** Open Macros & AFK, choose WASD, press Start, confirm and switch to an allowed target within three seconds. To stop, return to UNO, click Stop, or close it normally. A forcibly terminated Windows process may not release a synthetic held key; use normal Stop/Close. Only RGB playback remains eligible for background worker mode.

## What's new in 4.1

- **RGB smoothing (0–100%)** in Music. Softens transitions using elapsed-time RGB interpolation rather than changing the animation speed or FPS target.
- **Fade smoothing (0–100%)** in Gaming. Rising RGB channels respond immediately; falling channels fade smoothly, including FNF. Start at 35–50% and adjust to taste. 0% preserves the original behavior.
- **FNF lane keys can be typed directly** in editable fields (e.g. `D`, `F`, `J`, `K`); dropdowns remain optional. Modifiers accept `Ctrl L/R`, `Shift L/R`, and `Alt L/R`; invalid or repeated physical keys are rejected.
- Both smoothing controls are saved in profiles and also used by background playback on Linux and Windows. Existing profiles default to 0%. Hardware updates are still limited by the selected FPS and actual USB throughput; native firmware effects are unchanged.
- No firmware update needed for users already running the required compatible custom firmware. Windows physical testing is still pending.

## What's new in 4.0

- Fury Command: original dark blue / cyan control center with a transparent TS61 product image, app mode, actual sent FPS during animation, target FPS, brightness and active palette.
- Home is the default view. Open Lighting for the large interactive keyboard, custom color wheel and brush tools. Music and Gaming keep running when changing pages.
- Bundled Tektur Regular and Bold, registered privately on Linux (Fontconfig) and Windows (GDI). If private registration fails, the system font is used. The Tektur files remain licensed under [SIL OFL 1.1](assets/fonts/OFL.txt), not MIT.
- The existing eleven themes remain available (eleven total). The new default is Fury Command; profiles and LED mapping are unchanged. The keyboard product cutout is AI-edited from the supplied reference and represents the device, not a live view of its LEDs.
- No firmware flash or protocol changes. Windows 4.0 requires physical testing.

## What's new in 3.9

- A shared HSV color wheel with brightness, editable HEX/RGB values, old/new preview and quick colors in Lighting, Music, Gaming and FNF.
- The Lighting editor opens in expanded painting mode. Click **More tools** to reveal selection groups, gradients, patterns and recent colors; **Expand editor** restores the larger keyboard. Drag a brush or eraser across multiple keys without skipping intermediate keys, and use the quick palette and undo/redo. Right-click a palette color to choose color B.
- Ten original audio-reactive interpretations of the reference effects: Soft vertical spectrum, Rock center burst, Clouds and flakes, Voice field, Liquid stream, Radial bloom, Cascading petals, Moonlit clouds, Sound mountains, and Silk rain. All work with manual or song-derived colors and the background worker.

This update does not modify firmware. The Windows backend remains experimental until tested on a physical TS61.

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
| Operating system | Linux (developed for CachyOS/Arch Linux); Windows 10/11 x64 (experimental, hardware validation pending) |
| Device | FuryCube TS61/RFG61, USB ID `0603:0061` |
| Firmware | Compatible Stage 2 Hotfix, custom HID protocol `86 54 53 02` |
| UI | Python 3 with Tkinter |
| Audio | Linux: `pactl`, `parec`; Windows: PyAudioWPatch WASAPI loopback |
| Windows HID | hidapi over the built-in Windows HID driver; no driver replacement |

Version 3.5 introduced an **experimental Windows port**. Version 3.8 added background Gaming, a local now-playing panel, and the original Fury Strike dashboard to the shared codebase. It shares the same GUI,
61-key map, 86 visualizers, eleven themes, three languages and existing lighting
protocol. Windows uses HIDAPI and WASAPI loopback instead of Linux hidraw and
PulseAudio. Background playback uses a Windows user-session file-lock handoff.
Version 3.5 was built successfully by GitHub Actions. The new 3.9 modules have offline tests; actual Windows Raw Input, WinRT media artwork, audio capture and physical LED output still require real testing. The Linux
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

## Install on Windows (experimental)

**Windows 10/11 x64 with compatible custom firmware already installed.**
Firmware flashing from Windows is not part of this port. Do not replace the
keyboard driver with WinUSB or Zadig. No administrator privileges are needed for
ordinary application operation.

### Portable Windows package

A GitHub Actions workflow (`windows-build.yml`) builds a portable x64 ZIP on a
Windows runner. Once a build has completed, download the artifact from the
repository's Actions page or a verified release asset. Extract the complete ZIP
and run `FuryTS61-UNO.exe` inside the extracted folder. Keep the companion
`_internal` directory next to the executable. The console-enabled executable
supports both the GUI and diagnostic commands.

Use PowerShell in that folder:

```powershell
.\FuryTS61-UNO.exe --demo
.\FuryTS61-UNO.exe device-info
.\FuryTS61-UNO.exe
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

The tests cover the simulated HID protocol, frame construction, theme palettes, language mappings and detached worker handoff/stop using a fake audio reader and keyboard. Windows adapter tests verify vendor-interface selection, report framing, protocol checks, loopback-only capture, and teardown with simulated dependencies. The original custom protocol worked on one physical device. The latest UI has not been verified on a real display or keyboard in the development environment. Please report issues with the version, operating system, USB ID, firmware stage and non-sensitive error logs. Do not upload private firmware dumps.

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
