"""
noon_afterimages

Eyes closed at noon. Discs of sunlight that fell through leaves drift over warm eyelids, and the
canvas gets tired of them as an eye does: wherever light has rested, its opposite color stays behind.
At the end the sun leaves and only the afterimages remain.
"""

from pathlib import Path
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
from lib.shaders import PostFX, draw_fullscreen, load_shader
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
FRAMES_DIR = frames_dir(SKETCH_DIR)
FPS = 60
DURATION_SEC = 24  # the last seconds belong to the afterimages alone
TOTAL_FRAMES = DURATION_SEC * FPS
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE

W, H = 960, 540  # simulation grid; the shader enlarges it smoothly
WARM_UP = 5.0  # seconds simulated before the first frame, so that it opens on a living picture
SUN_LEAVES, SUN_GONE = 17.5, 20.5
TAU_FRESH, TAU_OLD = 1.9, 7.0  # seconds until a tired spot recovers

rng = np.random.default_rng()
SEED = random.uniform(0, 1000)
fx = PostFX(bloom=0.35, bloom_threshold=0.72, tonemap=0.0, vignette=0.22, grain=0.035)


def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


# Discs of light in clusters, one per branch; units are canvas heights.
# One branch somewhere in each cell of a loose 5 x 3 grid: uneven, but never an empty middle.
CLUSTERS = 15
N = 300
cell = np.stack(np.meshgrid(np.arange(5), np.arange(3)), -1).reshape(-1, 2)
home = (cell + rng.uniform(0.05, 0.95, (CLUSTERS, 2))) * (0.516, 0.533) - (0.4, 0.3)
branch = rng.choice(CLUSTERS, N, p=rng.dirichlet(np.full(CLUSTERS, 2.5)))
lean = rng.uniform(0, np.pi, CLUSTERS)[branch]  # patches stretch along their branch
along, across = rng.normal(0, 0.16, N), rng.normal(0, 0.055, N)
offset = np.column_stack([along * np.cos(lean) - across * np.sin(lean), along * np.sin(lean) + across * np.cos(lean)])
radius = 0.014 + 0.085 * rng.beta(1.3, 4.0, N)
strength = rng.uniform(0.25, 0.75, N)
sway_phase = rng.uniform(0, 2 * np.pi, CLUSTERS)
sway_speed = rng.uniform(0.35, 0.7, CLUSTERS)
leaf_phase = rng.uniform(0, 2 * np.pi, (N, 2))
leaf_speed = rng.uniform(0.5, 1.3, N)

# The gaze wanders: a rest, then a slow glance elsewhere.
glance_at = np.cumsum(rng.uniform(2.3, 3.4, 12)) - WARM_UP + 1.0
angle = rng.uniform(0, 2 * np.pi) + np.cumsum(rng.uniform(1.7, 2.9, 12))
glance = np.column_stack([np.cos(angle) * 0.34, np.sin(angle) * 0.2]) * rng.uniform(0.75, 1.2, (12, 1))

fresh = np.zeros((H, W), np.float32)
old = np.zeros((H, W), np.float32)
field = None
texture = None


def sunlight(t):
    return 1.0 - smooth(SUN_LEAVES, SUN_GONE, t)


def light(t):
    """Sum of all discs at second ``t``, as it falls on the retina."""
    wind = 0.45 + 0.55 * smooth(3, 10, t)
    gaze = (glance * smooth(glance_at, glance_at + 0.9, t)[:, None]).sum(0)
    sway = np.sin(sway_speed * t + sway_phase) + 0.4 * np.sin(2.3 * sway_speed * t + 2 * sway_phase)
    xy = home[branch] + offset * (1 + 0.1 * sway[branch, None]) + gaze
    xy[:, 0] += 0.085 * wind * sway[branch] + 0.012 * np.sin(leaf_speed * t + leaf_phase[:, 0])
    xy[:, 1] += 0.03 * wind * np.cos(sway_speed[branch] * t + sway_phase[branch]) + 0.01 * np.cos(leaf_speed * t + leaf_phase[:, 0])
    # Light that leaves one side comes back on the other.
    xy[:, 0] = (xy[:, 0] + 0.4) % 2.58 - 0.4
    xy[:, 1] = (xy[:, 1] + 0.3) % 1.6 - 0.3
    edge = smooth(-0.4, -0.15, xy[:, 0]) * (1 - smooth(1.93, 2.18, xy[:, 0])) * smooth(-0.3, -0.12, xy[:, 1]) * (1 - smooth(1.12, 1.3, xy[:, 1]))
    open_leaf = smooth(-0.55, 0.5, np.sin(0.55 * leaf_speed * t + leaf_phase[:, 1]))
    power = strength * open_leaf * edge * sunlight(t)

    out = np.zeros((H, W), np.float32)
    for (x, y), r, p in zip(xy * H, radius * H, power):
        if p < 0.004:
            continue
        soft = 1.5 + 0.16 * r  # a sun disc has a penumbra
        x0, x1 = max(0, int(x - r - soft)), min(W, int(x + r + soft) + 2)
        y0, y1 = max(0, int(y - r - soft)), min(H, int(y + r + soft) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        gy, gx = np.ogrid[y0:y1, x0:x1]
        d = np.sqrt((gx - x) ** 2 + (gy - y) ** 2)
        out[y0:y1, x0:x1] += p * (1 - smooth(r - soft, r + soft, d)).astype(np.float32)
    return 1 - np.exp(-1.5 * out)


def tire(seen, dt):
    """A spot tires quickly while it is lit and recovers slowly in the dark."""
    global fresh, old
    for state, rise, fall in ((fresh, 0.7, TAU_FRESH), (old, 2.2, TAU_OLD)):
        state += (seen - state) * np.where(seen > state, dt / rise, dt / fall)


def setup():
    global field, texture
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    field = load_shader(SKETCH_DIR / "noon_afterimages.glsl")
    texture = py5.create_image(W, H, py5.RGB)
    fx.setup()
    for t in np.arange(-WARM_UP, 0, 1 / 15):
        tire(light(t), 1 / 15)


def draw():
    t = py5.frame_count / FPS
    seen = light(t)
    tire(seen, 1 / FPS)
    # Only what is no longer lit shows as an afterimage.
    state = np.stack([seen, np.clip(fresh - seen, 0, 1), np.clip(old - np.maximum(seen, 0.5 * fresh), 0, 1)], axis=-1)
    dither = rng.random((H, W, 1)) - 0.5
    pixels = np.clip(np.sqrt(state) * 255 + 0.5 + dither, 0, 255).astype(np.uint8)
    py5.create_image_from_numpy(pixels, "RGB", dst=texture)
    draw_fullscreen(field, state=texture, stateSize=(W, H), seed=SEED, warmth=float(0.25 + 0.75 * sunlight(t)))
    fx.apply()
    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
