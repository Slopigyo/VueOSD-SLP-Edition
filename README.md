# VueOSD SLP Edition

An independent, unofficial fork of [wkumik’s VueOSD / Digital FPV OSD Tool](https://github.com/wkumik/Digital-FPV-OSD-Tool), based on v1.9.0. Thanks to the original author and contributors for the renderer, player and telemetry tools. SLP Edition adds [WTFOS v1 canvas repair](#dji--wtfos-v1-canvas-detection), playback fixes and a separate update channel. It is not an official upstream release.

Overlay MSP-OSD data onto FPV DVR video footage. Supports Betaflight, INAV, ArduPilot, and BetaFPV P1. Compatible with [Ruby FPV](https://rubyfpv.com/) and [Onyx FPV](https://onyxfpv.com/) via standard MSP-OSD format.

Reads `.osd` and `.srt` files recorded alongside your DVR video and renders the
HUD elements directly onto the footage — frame-accurate, GPU-accelerated.
![Original VueOSD interface](https://github.com/user-attachments/assets/eab2d3aa-94e0-401b-9568-39ad38457fd3)


---

## Features

- Frame-accurate OSD overlay
- Betaflight, INAV & ArduPilot font support (SneakyFPV HD fonts available in Git clones)
- Firmware auto-detected from OSD file header
- WTFOS / DJI O3 support (auto-detected 60×22 grid)
- BetaFPV P1 embedded OSD support
- Compatible with [Ruby FPV](https://rubyfpv.com/) and [Onyx FPV](https://onyxfpv.com/) (standard MSP-OSD format)
- SRT telemetry bar (speed, altitude, satellites, signal)
- GPU-accelerated encoding (NVIDIA NVENC, AMD AMF, Intel QSV, VAAPI, VideoToolbox) with automatic CPU fallback
- ColorTrans color correction with LUT preview
- Transparent overlay export (VP9 alpha)
- Trim, scale, offset, opacity controls
- Built-in video player with scrubbing, frame stepping and shuttle playback
- Two-layer preview compositing (instant OSD/SRT slider response)
- Keyboard shortcuts (play, scrub, trim, shuttle, step)
- Custom font import (add your own OSD fonts)
- Upscale to 1440p, 2.7K or 4K
- Target bitrate encoding (auto-matched to source, 1–100 Mbit/s)
- Light and dark theme with custom colour editor
- UI scaling (100% – 175%)

---

## Getting SLP Edition

Use **`vueosd-full`**, the default branch. `main` tracks the original project and does not contain the SLP changes. A Git clone includes `fonts/`; GitHub source ZIPs omit it. If you already have a working font folder, keep it.

```bash
git clone --branch vueosd-full https://github.com/Slopigyo/VueOSD-SLP-Edition.git
```

At startup, SLP Edition checks only [this fork’s GitHub Releases](https://github.com/Slopigyo/VueOSD-SLP-Edition/releases) for a newer stable version. Installation requires confirmation. Branch pushes alone do not trigger an update. For a Git checkout, pull the branch instead of installing over your working tree. The manual **Download fonts** button also uses this fork only and requires a published `fonts.zip` asset. Neither check falls back to upstream.

## Quick Start — Windows

Double-click **`VueOSD.bat`**

On first run it will:
1. Install Python dependencies automatically
2. Install FFmpeg automatically (via winget)
3. Launch the app

No manual setup required.

---

## Quick Start — Linux / macOS

```bash
chmod +x run.sh
./run.sh
```

Install FFmpeg separately:
```bash
sudo apt install ffmpeg        # Ubuntu/Debian
sudo dnf install ffmpeg        # Fedora
sudo pacman -S ffmpeg          # Arch
brew install ffmpeg            # macOS
```

---

## DJI / WTFOS v1 canvas detection

Open or drop a video and its `.osd` as usual. VueOSD validates the frame records before choosing a font or drawing the preview and export. The **Files** panel shows the result. Correct HD and genuine SD headers are left alone.

Some HD goggles write a 30×15 SD header but store 60×22 HD frames. **If you know a folder contains only HD WTFOS recordings**, open one of its `.osd` files and enable **Files → Known HD WTFOS folder** once. VueOSD rechecks the open file immediately and remembers that exact folder for future sessions (not its subfolders). Uncheck it to revoke the setting. Leave mixed or unknown folders unchecked: some SD recorders also store 1,320 characters per frame. Neither the filename, video resolution nor **HD tiles** authorizes repair.

Only the known six-byte canvas field is replaced, in memory. The original `.osd`, video and SRT are not rewritten. Ambiguous files keep their declared grid and display a review notice. A malformed v1 file cannot be exported as a valid overlay. Ruby, MSPOSD v2 and embedded P1 recordings do not use the v1 repair.

For unattended processing, set `expected_hd=True` in `ProcessingConfig` **only for a known HD source**; the default is `False`. For parser-only use:

```python
from osd_parser import parse_osd

osd = parse_osd(osd_path, expected_hd=True, log=print)  # known HD source
```

The header regression tests generate files with the six reported sizes and frame counts. To also check the original recordings read-only, set `WTFOS_SAMPLE_DIR` to their folder and run `python -m unittest discover -s tests -p test_wtfos_header.py`. Only the `.osd` files are needed for this test. Keep private flight data in `recordings-local/` (ignored by Git) or outside the checkout. Telemetry can identify flight and home locations.

---

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| Space | Play / Pause |
| Left / Right | Step back / forward one frame |
| Shift + Left / Right | Step back / forward 10 frames |
| J | Step backward one frame |
| K | Pause |
| L | Play forward / increase speed |
| I / O | Set trim in / out at current position |
| Home / End | Jump to start / end |

---

## Build Standalone Executable

**Windows** — run `build.bat` after first launch (produces `dist\VueOSD.exe`)
**Linux/macOS** — run `./build.sh` (produces `dist/VueOSD`)

The resulting binary needs no Python installation on the target machine.
Bundle it with `ffmpeg.exe` (Windows) or ensure `ffmpeg` is on PATH.

---

## Manual Setup

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

---

## File Structure

```
main.py              Main application (PyQt6 GUI)
player.py            Video player widgets (canvas, timeline, transport)
video_processor.py   FFmpeg pipeline, GPU detection, encoding
osd_renderer.py      Numpy-based OSD compositor (~1 ms/frame)
osd_parser.py        .osd binary format parser
p1_osd_parser.py     BetaFPV P1 embedded OSD extractor
srt_parser.py        .srt telemetry parser
font_loader.py       OSD font loader (multi-column HD fonts)
fonts/               OSD font packs (Betaflight, INAV, ArduPilot)
```

---

## Credits

See [CREDITS.md](docs/CREDITS.md) for full attribution — including SneakyFPV (fonts)
and Walksnal (original OSD tool concept).

## Licence

The VueOSD source is [MIT-licensed](LICENSE). The original notices in [docs/LICENSE](docs/LICENSE) and [docs/LICENSE.md](docs/LICENSE.md) are retained. Fonts, libraries and other third-party components have their own terms; see [credits](docs/CREDITS.md) before redistributing them.
