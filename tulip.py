#!/usr/bin/env python3
"""Lavender Tulip - procedural 3D bouquet animation (NumPy + OpenCV + FFmpeg).

Adapted from Stargazer Lily by Suhail Khan.

    python tulip.py            # 14 s video -> tulip.mp4
    python tulip.py --preview  # still frames
    python tulip.py --fast     # half-resolution (720x1280) quick render
"""
import math
import multiprocessing as mp
import os
import subprocess
import sys

import cv2
import numpy as np

FAST = "--fast" in sys.argv     # read at import so worker processes (spawn) agree
W, H, FPS, DURATION = (720, 1280, 30, 14.0) if FAST else (1440, 2560, 30, 14.0)
FRAMES = int(FPS * DURATION)
SS = 2                          # supersampling
K = W / 1080
UNIT = 300.0                    # design pixels (1080x1920 canvas) per world unit
DIST = 9.0
CENTER_Y = -0.42                # world height that sits at the middle of the frame


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)


def rgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255


def mix(c, colour, t):
    return c + (colour - c) * np.clip(t, 0, 1)[..., None]


def at(px, py, z=0.0):
    """Design-canvas position -> world."""
    return np.array([(px - 540) / UNIT, (960 - py) / UNIT, z], np.float32)


def bez(p0, p1, p2, p3, t):
    t = np.asarray(t, np.float32)[..., None]
    s = 1 - t
    return s**3 * p0 + 3 * s * s * t * p1 + 3 * s * t * t * p2 + t**3 * p3


def noise(U, V, seed, fu, fv):
    g = np.random.RandomState(seed).rand(fu + 1, fv + 1).astype(np.float32)
    return cv2.remap(g, ((V + 1) / 2 * fv).astype(np.float32), (U * fu).astype(np.float32), cv2.INTER_LINEAR)


class Part:
    def __init__(self, shape, colour, start, span, hair=0, seed=0, gloss=0.08):
        self.shape, self.colour = shape, np.clip(colour, 0, 1).astype(np.float32)
        self.start, self.span, self.gloss = start, span, gloss
        rng = np.random.RandomState(seed)
        nu, nv = colour.shape[:2]
        # fuzz: (row, column, length, angle jitter, delay) along both edges
        self.hair = [(rng.randint(int(nu * 0.12), nu), 0 if rng.rand() < 0.5 else nv - 1,
                      rng.uniform(4, 16), rng.uniform(-0.9, 0.9), rng.rand()) for _ in range(hair)]


# --------------------------------------------------------------------- parts
def tepal(origin, axis, phi, height, radius, width, flare, start, seed, tint):
    """One tulip tepal wrapped on an egg-shaped cup.

    origin/axis: bottom of the cup and its (unit) growing direction, in world units.
    phi: angle around the cup (pi/2 faces the camera). flare: how far the tip opens.
    """
    nu, nv = 110, 55
    U, V = np.meshgrid(np.linspace(0, 1, nu, dtype=np.float32), np.linspace(-1, 1, nv, dtype=np.float32), indexing="ij")
    rng = np.random.RandomState(seed)
    phase = rng.rand() * 6
    e1 = np.array([axis[1], -axis[0], 0], np.float32)
    e2 = np.array([0, 0, 1], np.float32)
    rad = math.cos(phi) * e1 + math.sin(phi) * e2
    tang = -math.sin(phi) * e1 + math.cos(phi) * e2
    bulge = np.sin(math.pi * U ** 0.8).clip(0) ** 0.7
    # ovate outline: narrow base, full belly, rounded pointed tip
    w = width * np.sqrt(np.clip(1 - ((U - 0.52) / 0.5) ** 2, 0, 1)) + 0.03 * (1 - U)

    def shape(bloom):
        o = flare * bloom
        r = radius * (0.20 + 0.80 * bulge) + radius * 0.10 * U ** 4 + radius * o * 0.95 * U ** 2.6
        r = r * (1 + 0.025 * np.sin(U * 9 + V * 3 + phase) * np.abs(V))
        r = r * (1 + 0.05 * np.exp(-(V / 0.4) ** 2) * bulge)           # soft ridge down the middle
        z = height * U * (1 - 0.28 * o * U ** 2)
        th = np.clip(V * w / np.maximum(r, 0.04), -1.45, 1.45)         # wrap sideways around the cup
        p = origin + axis * z[..., None] + rad * (r * np.cos(th))[..., None] + tang * (r * np.sin(th))[..., None]
        return p.astype(np.float32)

    shp = U.shape + (3,)
    col = np.broadcast_to(rgb(*tint), shp).copy()                                  # lavender
    col = mix(col, rgb(234, 222, 250), ease(0.55, 1.0, np.abs(V)) * 0.7)          # pale flanks
    col = mix(col, rgb(150, 108, 202), np.exp(-(V / 0.55) ** 2) * ease(0.35, 0.95, U) * 0.55)   # deeper violet up top
    col = mix(col, rgb(208, 186, 240), np.exp(-(V / 0.07) ** 2) * ease(0.1, 0.5, U) * 0.5)      # midrib glow
    vein = np.abs(np.cos(V * 15 + 2.0 * noise(U, V, seed + 5, 6, 4))) ** 10
    col = mix(col, rgb(122, 84, 178), vein * 0.22 * bulge)                         # feathery veins
    col = mix(col, rgb(204, 214, 168), (1 - ease(0.0, 0.25, U)) * 0.85)           # green-white base
    col = mix(col, rgb(244, 238, 252), ease(0.9, 1.0, np.abs(V)) * 0.7)           # bright edge
    col = mix(col, rgb(240, 234, 252), ease(0.93, 1.0, U) * 0.3)
    col *= (0.94 + 0.12 * noise(U, V, seed, 11, 7))[..., None]
    col *= (0.96 + 0.08 * noise(U, V, seed + 2, 90, 60))[..., None]                # grain
    return Part(shape, col, start, 2.6, hair=200, seed=seed)


def tube(points, r0, r1, c0, c1, start, span=1.8, seed=0, nu=70, nv=13):
    U, V = np.meshgrid(np.linspace(0, 1, nu, dtype=np.float32), np.linspace(-1, 1, nv, dtype=np.float32), indexing="ij")
    pts = bez(*points, U[:, 0])
    tan = unit(np.gradient(pts, axis=0))
    a = unit(np.cross(tan, np.array([0, 0, 1], np.float32)))
    c = np.cross(tan, a)
    th = (V + 1) * math.pi
    rad = ((r0 + (r1 - r0) * U) / UNIT)[..., None]
    p = pts[:, None] + rad * (np.cos(th)[..., None] * a[:, None] + np.sin(th)[..., None] * c[:, None])
    col = c0 + (c1 - c0) * U[..., None]
    col = col * (0.85 + 0.3 * noise(U, V, seed, 50, 8))[..., None]
    p = p.astype(np.float32)
    return Part(lambda _: p, col, start, span, gloss=0.15)


def pod(a, b, radius, colour, tip_colour, start, seed, hair=0):
    """Small spindle running from a to b (anthers, stigma)."""
    U, V = np.meshgrid(np.linspace(0, 1, 40, dtype=np.float32), np.linspace(-1, 1, 25, dtype=np.float32), indexing="ij")
    axis = b - a
    side = unit(np.cross(axis, np.array([0, 0, 1], np.float32)))
    front = unit(np.cross(side, axis))
    th = (V + 1) * math.pi
    r = radius / UNIT * np.sin(math.pi * U ** 0.8).clip(0) ** 0.7 + 0.01 * (1 - U)
    p = a + U[..., None] * axis + r[..., None] * (np.cos(th)[..., None] * side + np.sin(th)[..., None] * front)
    col = colour + (tip_colour - colour) * (np.abs(np.cos(1.5 * th)) ** 3 * np.sin(math.pi * U).clip(0))[..., None]
    col = col * (0.8 + 0.4 * noise(U, V, seed, 20, 14))[..., None]
    p = p.astype(np.float32)
    return Part(lambda _: p, col, start, 2.0, hair=hair, seed=seed)


def leaf(p0, p1, p2, p3, width, start, seed):
    """Long arching strap leaf following a bezier midrib."""
    nu, nv = 80, 21
    U, V = np.meshgrid(np.linspace(0, 1, nu, dtype=np.float32), np.linspace(-1, 1, nv, dtype=np.float32), indexing="ij")
    mid = bez(p0, p1, p2, p3, U[:, 0])
    tan = unit(np.gradient(mid, axis=0))
    side = unit(np.stack([-tan[:, 1], tan[:, 0], 0 * tan[:, 0]], -1))
    w = width / UNIT * np.sin(math.pi * U ** 0.55).clip(0) ** 0.75 * (1 - 0.35 * U) + 0.008
    p = mid[:, None] + side[:, None] * (V * w)[..., None]
    p[..., 2] += 0.45 * w * np.abs(V) + 0.025 * np.sin(U * 14 + V * 2 + seed) * np.abs(V)   # folded along the midrib
    col = mix(np.broadcast_to(rgb(24, 98, 54), p.shape), rgb(98, 170, 112), U)
    col = mix(col, rgb(170, 208, 184), 0.30 * noise(U, V, seed, 12, 6))                      # waxy bloom
    col = mix(col, rgb(160, 206, 150), np.exp(-(V / 0.07) ** 2) * 0.6)
    col = mix(col, rgb(214, 224, 188), (1 - ease(0.0, 0.1, U)) * 0.8)
    col = col * (0.85 + 0.3 * noise(U, V, seed + 1, 40, 10))[..., None]
    p = p.astype(np.float32)
    return Part(lambda _: p, col, start, 2.2, gloss=0.12)


# --------------------------------------------------------------------- scene
# base of the cup (design px), depth, lean (rad), height px, radius px, flare
TULIPS = [
    ((388, 930), 0.10, -0.16, 330, 130, 0.55),
    ((700, 735), 0.40, 0.12, 345, 135, 0.45),
    ((548, 1190), 0.80, 0.03, 300, 122, 0.65),
    ((880, 1075), 0.20, 0.30, 235, 84, 0.0),      # closed bud
]
STEM_BASE = (540, 1760)
LEAVES = [  # four design points, half width px, depth
    ((525, 1760), (470, 1500), (300, 1300), (110, 1390), 62, -0.50),
    ((560, 1760), (640, 1520), (800, 1330), (985, 1430), 62, -0.50),
    ((535, 1760), (450, 1580), (330, 1480), (235, 1620), 52, -0.40),
    ((555, 1760), (650, 1600), (770, 1600), (870, 1770), 50, -0.40),
    ((550, 1740), (560, 1450), (520, 1260), (400, 1170), 48, -0.80),
]


def build_scene():
    scene = []
    green0, green1 = rgb(16, 78, 36), rgb(70, 152, 70)
    root = at(*STEM_BASE, -0.6)

    for i, (a, b, c, d, width, z) in enumerate(LEAVES):
        pts = [at(*a, z), at(*b, z + 0.05), at(*c, z + 0.1), at(*d, z + 0.15)]
        scene.append(leaf(*pts, width, 0.9 + 0.2 * i, 40 + i))

    for i, (base, z, lean, hpx, rpx, flare) in enumerate(TULIPS):
        start = 1.6 + 0.9 * i
        height, radius = hpx / UNIT, rpx / UNIT
        axis = np.array([math.sin(lean), math.cos(lean), 0], np.float32)
        origin = at(*base, z)

        end = origin - axis * 0.04
        c2 = end - axis * 0.85
        c1 = at(STEM_BASE[0] + (base[0] - STEM_BASE[0]) * 0.2, 1380, -0.55)
        scene.append(tube([root, c1, c2, end], 12, 8.5, green0, green1, 0.15 * i, 2.2, seed=i))

        for k in range(6):
            outer = k % 2 == 0
            phi = math.pi / 2 + k * math.pi / 3 + 0.25 * i
            scene.append(tepal(origin, axis, phi,
                               height * (1.0 if outer else 0.94), radius * (1.04 if outer else 0.97),
                               radius * (1.08 if outer else 1.0), max(0.0, flare + (0.1 if outer else -0.1)) if flare else 0.0,
                               start + 0.18 * k, 100 * i + k,
                               (184, 158, 224) if outer else (198, 174, 232)))

        if flare:    # six stamens and a pistil, visible once the cup opens
            for k in range(7):
                pistil = k == 6
                phi = k * math.pi / 3 + 0.5 * i
                rad = math.cos(phi) * np.array([axis[1], -axis[0], 0], np.float32) + math.sin(phi) * np.array([0, 0, 1], np.float32)
                top = origin + axis * height * (0.66 if pistil else 0.52 + 0.04 * (k % 2)) + (0 if pistil else rad * radius * 0.30)
                c1s = origin + axis * height * 0.2
                c2s = origin + axis * height * 0.4 + (0 if pistil else rad * radius * 0.22)
                scene.append(tube([origin + axis * 0.05, c1s, c2s, top], 7 if pistil else 4, 5 if pistil else 3,
                                  rgb(170, 190, 120), rgb(236, 232, 204), start + 2.4 + 0.05 * k, 1.4, seed=60 + k, nu=30, nv=9))
                if pistil:
                    scene.append(pod(top - axis * 0.04, top + axis * 0.11, 15, rgb(150, 170, 84), rgb(204, 214, 124), start + 3.4, 80 + i))
                else:
                    scene.append(pod(top - axis * 0.09, top + axis * 0.10, 10, rgb(58, 38, 86), rgb(104, 76, 130), start + 3.2 + 0.05 * k, 90 + 10 * i + k))
    return scene


# ----------------------------------------------------------------- rendering
def zoom_at(t):
    return 0.98 + 0.07 * float(ease(0, 11, t))


def camera(t):
    az = 0.20 * math.sin(2 * math.pi * (t / DURATION) - 1.1) * float(1 - 0.35 * ease(11, 14, t))
    el = 0.05 * math.sin(2 * math.pi * t / DURATION)
    ry = np.array([[math.cos(az), 0, math.sin(az)], [0, 1, 0], [-math.sin(az), 0, math.cos(az)]], np.float32)
    rx = np.array([[1, 0, 0], [0, math.cos(el), -math.sin(el)], [0, math.sin(el), math.cos(el)]], np.float32)
    return rx @ ry, zoom_at(t)


def project(p, cam):
    rot, zoom = cam
    q = p @ rot.T
    z = DIST - q[..., 2]
    f = UNIT * DIST * K * SS * zoom
    return np.stack([W * SS / 2 + q[..., 0] / z * f, H * SS * 0.49 - (q[..., 1] - CENTER_Y) / z * f], -1), z


def shade(p, col, rot, gloss):
    n = unit(np.cross(p[1:, 1:] - p[:-1, :-1], p[:-1, 1:] - p[1:, :-1])) @ rot.T
    n = np.where(n[..., 2:] < 0, -n, n)
    key = unit(np.array([-0.35, 0.55, 0.75], np.float32))
    diff = np.clip((n @ key + 0.3) / 1.3, 0, 1)[..., None]
    spec = np.clip(n @ unit(key + np.array([0, 0, 1], np.float32)), 0, 1)[..., None] ** 24
    base = 0.25 * (col[:-1, :-1] + col[1:, :-1] + col[1:, 1:] + col[:-1, 1:])
    return np.clip(base * (0.44 + 0.55 * diff) + spec * gloss, 0, 1)


def quads(a):
    return np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], axis=2)


def streaks(t):
    """Fine horizontal lavender light threads behind the blooms."""
    layer = np.zeros((H, W, 3), np.uint8)
    rng = np.random.RandomState(21)
    grow = float(ease(0.8, 4.0, t))
    zoom = zoom_at(t)
    for _ in range(2200):
        band = rng.randint(0, 6)
        cx, cy, spread = [(700, 560, 190), (430, 760, 230), (560, 1080, 250),
                          (860, 1020, 140), (540, 1330, 250), (520, 1580, 150)][band]
        x = cx + rng.normal(0, 110) + 16 * math.sin(2.0 * t + rng.rand() * 6)
        y = cy + rng.normal(0, spread * 0.28)
        half = rng.uniform(30, 200) * grow
        v = rng.randint(55, 165) * grow * (0.75 + 0.25 * math.sin(3 * t + rng.rand() * 6))
        sy = H * 0.49 + (y - 960 + UNIT * CENTER_Y) * K * zoom       # same mapping as project() for z = 0
        sx0 = W / 2 + (x - half - 540) * K * zoom
        sx1 = W / 2 + (x + half - 540) * K * zoom
        cv2.line(layer, (int(sx0 * 8), int(sy * 8)), (int(sx1 * 8), int(sy * 8)),
                 (int(v), int(v * 0.72), int(v * 0.82)), 1, cv2.LINE_AA, 3)
    return layer


SCENE = None


def init():
    global SCENE
    cv2.setNumThreads(1)
    SCENE = build_scene()


def render(frame):
    if SCENE is None:
        init()
    t = frame / FPS
    cam = camera(t)
    items_z, items = [], []

    for part in SCENE:
        if t < part.start:
            continue
        prog = float(ease(part.start, part.start + part.span, t))
        p = part.shape(float(ease(part.start + 0.6, part.start + 4.8, t)))
        xy, z = project(p, cam)
        nu, nv = p.shape[:2]
        u = (np.arange(nu - 1) + 0.5) / (nu - 1)
        jitter = np.random.RandomState(part.colour.shape[1]).rand(nu - 1, nv - 1)
        front = prog * 1.2 - u[:, None] - 0.14 * jitter         # grain-by-grain reveal
        mask = front > 0
        if not mask.any():
            continue
        col = shade(p, part.colour, cam[0], part.gloss)
        if prog < 0.999:
            col = np.clip(col + (np.exp(-(front / 0.05) ** 2) * (1 - prog))[..., None] * rgb(235, 190, 255), 0, 1)
        q = quads(xy)[mask]
        d = q - q.mean(axis=1, keepdims=True)
        q = q + 0.9 * d / np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-3)
        qz = quads(z)[mask].mean(axis=1)
        for pts, depth, c in zip(np.rint(q * 8).astype(np.int32), qz, (col[mask][:, ::-1] * 255).astype(np.uint8).tolist()):
            items.append((pts, c, False))
            items_z.append(depth)

        for row, column, length, jit, delay in part.hair:
            if row / nu > prog * 1.2 - 0.2 * delay - 0.05:
                continue
            start = xy[row, column]
            inward = xy[row, nv // 2] if column in (0, nv - 1) else start
            out = start - inward
            norm = math.hypot(*out)
            if norm < 2:
                continue
            ang = math.atan2(out[1], out[0]) + jit + 0.08 * math.sin(2.5 * t + delay * 20)
            end = start + length * K * SS * np.array([math.cos(ang), math.sin(ang)])
            shade_k = 0.65 + 0.35 * delay
            items.append((np.rint(np.stack([start, end]) * 8).astype(np.int32),
                          (int(244 * shade_k), int(222 * shade_k), int(236 * shade_k)), True))
            items_z.append(z[row, column] - 0.015)

    back = streaks(t)
    big = cv2.resize(back, (W * SS, H * SS))
    for i in np.argsort(-np.asarray(items_z), kind="stable"):
        pts, colour, is_hair = items[i]
        if is_hair:
            cv2.polylines(big, [pts], False, colour, 1, cv2.LINE_AA, 3)
        else:
            cv2.fillConvexPoly(big, pts, colour, cv2.LINE_8, 3)
    img = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)

    glow = cv2.subtract(img, (165, 165, 165, 0))
    img = cv2.addWeighted(img, 1.0, cv2.GaussianBlur(glow, (0, 0), 9 * K), 0.34, 0)
    fade = float(ease(0, 0.5, t) * (1 - ease(DURATION - 0.6, DURATION, t)))
    return cv2.convertScaleAbs(img, alpha=fade)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if "--preview" in sys.argv:
        for sec in (3.0, 6.0, 11.0):
            cv2.imwrite(os.path.join(here, f"preview_{sec}.png"), render(int(sec * FPS)))
        return
    out = os.path.join(here, "tulip.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with mp.Pool(min(os.cpu_count(), 8), initializer=init) as pool:
        for i, img in enumerate(pool.imap(render, range(FRAMES), chunksize=2)):
            ff.stdin.write(img.tobytes())
            if (i + 1) % 30 == 0:
                print(f"{i + 1}/{FRAMES}", flush=True)
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    print("saved", out)


if __name__ == "__main__":
    main()
