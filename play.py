"""Play the tulip inside VS Code: python play.py"""
import json
import os
import shutil
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
video = os.path.join(here, "tulip.mp4")

# autoplay + loop for VS Code's built-in video viewer (this folder only)
settings = os.path.join(here, ".vscode", "settings.json")
if not os.path.exists(settings):
    os.makedirs(os.path.dirname(settings), exist_ok=True)
    with open(settings, "w") as f:
        json.dump({"mediaPreview.video.autoPlay": True,
                   "mediaPreview.video.loop": True}, f, indent=2)

# render only if the video is not there yet
if not os.path.exists(video):
    subprocess.run([sys.executable, os.path.join(here, "tulip.py")], check=True)

code = shutil.which("code")
if not code:
    sys.exit("VS Code 'code' command not found. Click tulip.mp4 in the VS Code file list.")
subprocess.run([code, "-r", "tulip.mp4"], cwd=here, check=True)
