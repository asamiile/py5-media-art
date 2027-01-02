"""
geodesic_rift_mesh
------------------
Luminous Riemannian geodesic arcs and dual Voronoi-power fracture ridges
nucleating from the four outer margins of a deep lapis-ultramarine plane,
curving around moving curvature poles until they collide and interlock into
a glowing golden-coral topological web.

GLSL conformal-metric power-Voronoi rift field combined with 220 vectorized
boundary-to-interior geodesic filaments in NumPy batched via P2D QUADS,
finished with subtle PostFX.
"""

from pathlib import Path
import math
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
DURATION_SEC = 19
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS  # 1140 frames, 4-act evolution
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE
W, H = float(SIZE[0]), float(SIZE[1])
ASPECT = W / H

# Per-run stochastic parameters (no fixed seeds)
SEED = random.uniform(10.0, 950.0)

# 5 moving topological curvature poles in normalized shader space (x in [-0.88, 0.88], y in [-0.5, 0.5])
POLE_PARAMS = []
for i in range(5):
    POLE_PARAMS.append(
        {
            "cx": random.uniform(-0.52, 0.52),
            "cy": random.uniform(-0.28, 0.28),
            "rx": random.uniform(0.14, 0.28),
            "ry": random.uniform(0.10, 0.20),
            "ph": random.uniform(0.0, math.tau),
            "w": random.uniform(0.28, 0.48),
            "spin": 1.0 if i % 2 == 0 else -1.0,
        }
    )

# 220 boundary-to-interior geodesic filaments launching from all 4 outer edges
N_FILAMENTS = 220
N_STEPS = 54
fil_edge = np.arange(N_FILAMENTS) % 4  # 0=top, 1=bottom, 2=left, 3=right
fil_u = np.random.uniform(-0.92, 0.92, N_FILAMENTS)
fil_jitter = np.random.uniform(-0.18, 0.18, N_FILAMENTS)
fil_role = np.random.choice([0, 1, 2], size=N_FILAMENTS, p=[0.48, 0.34, 0.18])  # 0=ice-cyan, 1=gold, 2=coral
fil_width = np.random.uniform(3.8, 7.2, N_FILAMENTS)

FIL_COLORS = {
    0: (158, 228, 242, 145),  # #9ee4f2 Pale Ice-Cyan
    1: (246, 190, 60, 175),   # #f6be3c Marigold-Gold
    2: (240, 92, 56, 165),    # #f05c38 Cinnabar-Coral
}

field_shader = None
fx = PostFX(
    bloom=0.38,
    bloom_threshold=0.72,
    tonemap=0.88,
    vignette=0.14,
    grain=0.018,
)


def get_poles(progress: float):
    """Return 5 current pole tuples (x, y, weight, spin) for shader & geodesic integration."""
    tau = progress * math.tau
    out = []
    for p in POLE_PARAMS:
        px = p["cx"] + p["rx"] * math.cos(tau + p["ph"])
        py = p["cy"] + p["ry"] * math.sin(tau + p["ph"] * 1.3)
        out.append((px, py, p["w"], p["spin"]))
    return out


def draw_geodesic_filaments(progress: float, poles: list[tuple[float, float, float, float]]):
    """
    Integrate 220 boundary-to-interior geodesic curves deflected by the 5 moving
    Riemannian curvature poles and draw them as batched P2D QUADS ribbons.
    """
    half_w = 0.5 * ASPECT
    # Multi-act reach: filaments already extend partway in on frame 1, surge across interior in Acts II-III
    act_reach = 0.52 + 0.52 * math.sin(progress * math.pi)
    step_len = 0.024 * act_reach

    # Initial positions and inward launch directions along the 4 edges
    x = np.zeros(N_FILAMENTS, dtype=np.float64)
    y = np.zeros(N_FILAMENTS, dtype=np.float64)
    vx = np.zeros(N_FILAMENTS, dtype=np.float64)
    vy = np.zeros(N_FILAMENTS, dtype=np.float64)

    slide = 0.08 * math.sin(progress * math.tau + SEED * 0.2)
    m0 = fil_edge == 0  # top
    x[m0] = (fil_u[m0] + slide) * half_w
    y[m0] = 0.52
    vx[m0] = fil_jitter[m0]
    vy[m0] = -1.0

    m1 = fil_edge == 1  # bottom
    x[m1] = (fil_u[m1] - slide) * half_w
    y[m1] = -0.52
    vx[m1] = fil_jitter[m1]
    vy[m1] = 1.0

    m2 = fil_edge == 2  # left
    x[m2] = -half_w - 0.02
    y[m2] = (fil_u[m2] + slide) * 0.48
    vx[m2] = 1.0
    vy[m2] = fil_jitter[m2]

    m3 = fil_edge == 3  # right
    x[m3] = half_w + 0.02
    y[m3] = (fil_u[m3] - slide) * 0.48
    vx[m3] = -1.0
    vy[m3] = fil_jitter[m3]

    # Normalize launch velocities
    vlen = np.maximum(np.hypot(vx, vy), 1e-6)
    vx /= vlen
    vy /= vlen

    # Integrate N_STEPS forward in vectorized NumPy
    traj_x = np.empty((N_STEPS, N_FILAMENTS), dtype=np.float64)
    traj_y = np.empty((N_STEPS, N_FILAMENTS), dtype=np.float64)
    traj_x[0] = x
    traj_y[0] = y

    pole_arr = np.array(poles, dtype=np.float64)  # (5, 4)

    for s in range(1, N_STEPS):
        # Compute geodesic curvature deflection from all 5 poles
        ax = np.zeros(N_FILAMENTS, dtype=np.float64)
        ay = np.zeros(N_FILAMENTS, dtype=np.float64)
        for k in range(5):
            dx = x - pole_arr[k, 0]
            dy = y - pole_arr[k, 1]
            r2 = dx * dx + dy * dy + 0.032
            inv = pole_arr[k, 2] / (r2 * np.sqrt(r2))
            # Tangential swirl + gentle lensing pull
            ax += (-dy * pole_arr[k, 3] * 0.55 - dx * 0.25) * inv
            ay += (dx * pole_arr[k, 3] * 0.55 - dy * 0.25) * inv

        vx = vx + ax * 0.018
        vy = vy + ay * 0.018
        vlen = np.maximum(np.hypot(vx, vy), 1e-6)
        vx /= vlen
        vy /= vlen

        x = x + vx * step_len
        y = y + vy * step_len
        traj_x[s] = x
        traj_y[s] = y

    # Convert normalized shader coords to 4K screen pixels (note: GLSL y=0 is bottom, py5 y=0 is top)
    px = traj_x * H + 0.5 * W
    py_c = (0.5 - traj_y) * H

    # Build tapered ribbon quads for all (N_STEPS - 1) segments
    x0 = px[:-1]
    y0 = py_c[:-1]
    x1 = px[1:]
    y1 = py_c[1:]

    dx = x1 - x0
    dy = y1 - y0
    slen = np.maximum(np.hypot(dx, dy), 1e-4)
    nx = -dy / slen
    ny = dx / slen

    # Taper width smoothly toward interior tips
    taper = np.linspace(1.0, 0.18, N_STEPS - 1)[:, None]
    hw = 0.5 * fil_width[None, :] * taper

    py5.no_stroke()
    for role in (0, 2, 1):
        mask = fil_role == role
        if not np.any(mask):
            continue
        ox = nx[:, mask] * hw[:, mask]
        oy = ny[:, mask] * hw[:, mask]
        ax0, ay0 = x0[:, mask], y0[:, mask]
        ax1, ay1 = x1[:, mask], y1[:, mask]

        q0 = np.stack([ax0 - ox, ay0 - oy], axis=-1)
        q1 = np.stack([ax0 + ox, ay0 + oy], axis=-1)
        q2 = np.stack([ax1 + ox, ay1 + oy], axis=-1)
        q3 = np.stack([ax1 - ox, ay1 - oy], axis=-1)
        verts = np.stack([q0, q1, q2, q3], axis=-2).reshape(-1, 2)

        py5.fill(*FIL_COLORS[role])
        py5.begin_shape(py5.QUADS)
        py5.vertices(verts)
        py5.end_shape()


def setup():
    global field_shader
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    field_shader = load_shader(SKETCH_DIR / "geodesic_rift_mesh.glsl")
    fx.setup()


def draw():
    progress = (py5.frame_count - 1) / float(max(TOTAL_FRAMES - 1, 1))
    poles = get_poles(progress)

    draw_fullscreen(
        field_shader,
        progress=progress,
        seed=SEED,
        pole0=poles[0],
        pole1=poles[1],
        pole2=poles[2],
        pole3=poles[3],
        pole4=poles[4],
    )
    draw_geodesic_filaments(progress, poles)
    fx.apply()

    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
