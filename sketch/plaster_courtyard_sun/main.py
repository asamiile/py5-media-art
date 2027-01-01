"""A plaster city seen from the air: sunlight turns through its painted courtyards as the camera drifts over."""

from pathlib import Path
import os
import random
import sys

import numpy as np
import py5

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from lib.animation import frames_dir, step_animation_frame
from lib.paths import sketch_dir
from lib.preview import preview_filename
from lib.shaders import draw_fullscreen, load_shader
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
FRAMES_DIR = frames_dir(SKETCH_DIR)
DURATION_SEC = 26
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
_, SIZE, _ = get_sizes()

TILE = 192  # cells per period; the camera crosses exactly one period, so the film loops
PLASTER, OCHRE, TERRACOTTA, SAGE, WATER = range(5)
rng = np.random.default_rng()
SEED = random.uniform(0, 100)
ORIGIN = (random.uniform(0, TILE), random.uniform(0, TILE))
STILLS = [float(v) for v in os.environ.get("PY5_STILLS", "").split(",") if v]  # loop phases to save while tuning


def split(x, y, w, h, smallest, largest):
    """Divide a rectangle into lots by uneven cuts."""
    if max(w, h) <= largest and (min(w, h) < smallest * 2 or rng.random() < 0.35):
        return [(x, y, w, h)]
    if w >= h:
        cut = int(np.clip(round(w * rng.uniform(0.32, 0.68)), smallest, w - smallest))
        return split(x, y, cut, h, smallest, largest) + split(x + cut, y, w - cut, h, smallest, largest)
    cut = int(np.clip(round(h * rng.uniform(0.32, 0.68)), smallest, h - smallest))
    return split(x, y, w, cut, smallest, largest) + split(x, y + cut, w, h - cut, smallest, largest)


def build_city():
    height = np.full((TILE, TILE), 1.0)
    phase = np.zeros((TILE, TILE))
    amp = np.zeros((TILE, TILE))
    mat = np.zeros((TILE, TILE), int)

    def put(x, y, w, h, z, m=PLASTER, ph=0.0, am=0.0):
        s = (slice(y, y + h), slice(x, x + w))
        height[s], mat[s], phase[s], amp[s] = z, m, ph % 1, am

    def color():
        return int(rng.choice([OCHRE, TERRACOTTA, SAGE], p=[0.36, 0.40, 0.24]))

    def court(x, y, w, h):
        z, ph, am, m = rng.uniform(7, 12), rng.random(), rng.uniform(0.3, 1.2), color()
        steps = min(min(w, h) // 2 - 2, int(rng.integers(3, 7)))
        put(x, y, w, h, z, PLASTER, ph, am)
        for i in range(1, steps + 1):
            put(x + i, y + i, w - 2 * i, h - 2 * i, z - 2.0 - (z - 3.0) * i / steps, m, ph, am * 0.3)
        i = steps + 1
        if min(w, h) - 2 * i >= 2 and rng.random() < 0.6:
            put(x + i, y + i, w - 2 * i, h - 2 * i, 0.4, WATER)

    def stairs(x, y, w, h):
        along_x, n = w >= h, max(w, h)
        top, ph, flip, m = rng.uniform(8, 13), rng.random(), rng.random() < 0.5, color()
        for i in range(n):
            k = (n - 1 - i if flip else i) / (n - 1)
            args = (1.5 + top * k, PLASTER if i % 7 else m, ph + 0.5 * k, 1.3)
            put(x + i, y, 1, h, *args) if along_x else put(x, y + i, w, 1, *args)

    def fins(x, y, w, h):
        z, ph, m, gap = rng.uniform(6, 11), rng.random(), color(), int(rng.integers(2, 4))
        put(x, y, w, h, 1.0, m)
        for i in range(0, w if w >= h else h, gap + 1):
            args = (z, PLASTER, ph + 0.02 * i, 2.2)
            put(x + i, y, 1, h, *args) if w >= h else put(x, y + i, w, 1, *args)

    def cluster(x, y, w, h):
        for bx, by, bw, bh in split(x, y, w, h, 2, 7):
            m = color() if rng.random() < 0.16 else PLASTER
            put(bx, by, bw, bh, rng.uniform(2, 13), m, rng.random(), rng.uniform(0.2, 1.8))

    def plaza(x, y, w, h):
        put(x, y, w, h, 1.6, SAGE if rng.random() < 0.4 else PLASTER)
        for _ in range(int(rng.integers(1, 4))):
            s = int(rng.integers(1, 4))
            put(x + int(rng.integers(1, max(2, w - s))), y + int(rng.integers(1, max(2, h - s))), s, s, rng.uniform(4, 14), color(), rng.random(), 1.0)

    def tower(x, y, w, h):
        z, ph = rng.uniform(13, 16), rng.random()
        put(x, y, w, h, z, PLASTER, ph, 1.5)
        put(x + w // 3, y + h // 3, max(1, w // 3), h - h // 3, 2.0, color())

    makers, odds = (court, stairs, fins, cluster, plaza, tower), (0.34, 0.16, 0.12, 0.20, 0.11, 0.07)
    for x, y, w, h in split(0, 0, TILE, TILE, 9, 24):
        street = int(rng.integers(1, 3))
        makers[rng.choice(len(makers), p=odds)](x, y, w - street, h - street)

    rgb = np.zeros((TILE, TILE, 3), np.uint8)
    rgb[..., 0] = np.round(height * 8)
    rgb[..., 1] = np.round(phase * 255)
    rgb[..., 2] = mat * 40 + np.round(amp * 16)
    return rgb


def setup():
    global city, shader
    py5.size(*SIZE, py5.P3D)
    py5.pixel_density(1)
    py5.hint(py5.DISABLE_TEXTURE_MIPMAPS)
    FRAMES_DIR.mkdir(exist_ok=True)
    city = py5.create_image_from_numpy(build_city(), bands="RGB")
    shader = load_shader(SKETCH_DIR / f"{WORK_NAME}.glsl")


def draw():
    i = py5.frame_count - 1
    phase = STILLS[min(i, len(STILLS) - 1)] if STILLS else i / TOTAL_FRAMES
    draw_fullscreen(shader, cityTex=city, tile=TILE, phase=phase, origin=ORIGIN, seed=SEED)
    if STILLS:
        py5.save_frame(str(FRAMES_DIR / "still-####.png"))
        if py5.frame_count >= len(STILLS):
            py5.exit_sketch()
            os._exit(0)
        return
    step_animation_frame(SKETCH_DIR, FRAMES_DIR, fps=FPS, total_frames=TOTAL_FRAMES, preview_name=PREVIEW_FILENAME)


py5.run_sketch()
