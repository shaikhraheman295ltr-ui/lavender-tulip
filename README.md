<div align="center">

# 🌷 Lavender Tulip

**A 3D lavender tulip bouquet built entirely in Python.**

<img src="assets/preview.gif" width="320" alt="Lavender tulip animation">

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-3D%20math-013243?logo=numpy&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-rendering-5C3EE8?logo=opencv&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-video-007808?logo=ffmpeg&logoColor=white)
[![Live demo](https://img.shields.io/badge/Live%20demo-Vercel-000000?logo=vercel&logoColor=white)](https://lavender-tulip.vercel.app)

**🌐 Live demo: [lavender-tulip.vercel.app](https://lavender-tulip.vercel.app)**

Adapted from the Stargazer Lily project by Suhail Khan.

</div>

---

## ✨ Features
- Three open lavender tulips and one closed bud, with egg-shaped cups made of six overlapping tepals
- Soft violet gradients, feathered veins, pale edges and fuzzy glowing rims
- Stamens and a pistil that appear as the cups open
- Long arching strap leaves with a waxy bloom
- Petals appear grain by grain, then open, with lavender light streaks behind
- 1440 × 2560 (QHD) vertical video, 30 fps, 14 seconds

## 📋 Requirements
| Tool | Purpose |
|---|---|
| Python 3.10 or newer | Runs the project |
| FFmpeg (on PATH) | Encodes the MP4 |
| NumPy, OpenCV | Installed from `requirements.txt` |
| VS Code (optional) | Plays the video inside the editor |

## ⚡ Quick setup (Windows)
```powershell
.\setup.bat
```
Creates a virtual environment, installs the libraries, renders the video and, if VS Code is available, installs the player and opens it.

## 🛠️ Manual setup

### Windows
```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tulip.py
```

### Linux / macOS
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python tulip.py
```

## ▶️ Usage
| Command | Result |
|---|---|
| `.\run.bat` | One-click: installs if needed, renders `tulip.mp4`, opens it |
| `python tulip.py` | Renders `tulip.mp4` (1440 × 2560) |
| `python tulip.py --fast` | Half-resolution render (720 × 1280), much quicker |
| `python tulip.py --preview` | Saves three still frames |
| `python play.py` | Opens the video in VS Code |
| `python terminal_play.py` | Plays inside the terminal |

### VS Code player (no video controls)
```powershell
code --install-extension tulip-player.vsix --force
```
Then press `Ctrl + Shift + P` → **Reload Window**.

## 🎨 Tweaking
- Colours: the `tint` values and `rgb(...)` calls inside `tepal()` (lavender is about `184, 158, 224`)
- Layout: the `TULIPS` list (cup base, depth, lean, height, radius, how far the tip opens)
- Leaves: the `LEAVES` list (four bezier points, width, depth)

## 🩹 Troubleshooting
| Problem | Fix |
|---|---|
| `ffmpeg` not found | Reopen the terminal, or add FFmpeg to PATH |
| `No module named cv2` | Use the Python inside `.venv` |
| Computer lags while rendering | Change `mp.Pool(min(os.cpu_count(), 8), ...)` to `mp.Pool(4, ...)` |
