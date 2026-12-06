"""Play tulip.mp4 inside the terminal. Stop with Ctrl+C."""
import os
import shutil
import sys
import time

import cv2

video = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tulip.mp4")
cap = cv2.VideoCapture(video)
if not cap.isOpened():
    sys.exit("tulip.mp4 not found. Run tulip.py first.")
fps = cap.get(cv2.CAP_PROP_FPS) or 30
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

os.system("")                                  # enables colour codes on Windows
sys.stdout.reconfigure(encoding="utf-8")
out = sys.stdout
out.write("\x1b[?1049h\x1b[?25l")              # separate screen, hide cursor
try:
    start, index, last_size = time.time(), 0, None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        index += 1
        if index < (time.time() - start) * fps and index < total:
            continue                           # terminal is slow: drop frames
        size = shutil.get_terminal_size()
        if size != last_size:
            out.write("\x1b[0m\x1b[2J")
            last_size = size
        # one character holds two pixels (top and bottom), video stays 9:16
        rows = max(2, min(size.lines - 1, int(size.columns * 8 / 9)))
        cols = max(2, int(rows * 2 * 9 / 16))
        img = cv2.resize(frame, (cols, rows * 2), interpolation=cv2.INTER_AREA).tolist()
        pad = " " * max(0, (size.columns - cols) // 2)
        lines = []
        for y in range(0, rows * 2, 2):
            cells = "".join(
                f"\x1b[38;2;{t[2]};{t[1]};{t[0]};48;2;{b[2]};{b[1]};{b[0]}m▀"
                for t, b in zip(img[y], img[y + 1]))
            lines.append(pad + cells + "\x1b[0m")
        out.write("\x1b[H" + "\n".join(lines))
        out.flush()
        time.sleep(max(0, start + index / fps - time.time()))
    time.sleep(3)                              # hold the final bloom
except KeyboardInterrupt:
    pass
finally:
    out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
    out.flush()
