"""
bryozoan_mantle_frills
----------------------
A colony of ruffled, translucent marine bryozoan ribbons anchored off-center in
deep forest-viridian water, unfurling hyperbolic biological pleats as a 3D
camera glides smoothly past their luminous coral-vermilion and warm-ivory edges.

Vectorized 3D hyperbolic differential-growth membrane ribbons in NumPy rendered
in native P3D with subsurface translucency, depth fog, and subtle PostFX.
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
from lib.shaders import PostFX
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
FRAMES_DIR = frames_dir(SKETCH_DIR)
DURATION_SEC = 16
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS  # 960 frames, seamless 3D camera orbit
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE

# Rich Saturated Color Field Palette (Forest Viridian ground + luminous coral/ivory/gold forms)
BG_DEEP = np.array([10.0, 52.0, 48.0])      # #0a3430 Deep Forest Viridian
BG_MID = np.array([18.0, 82.0, 74.0])       # #12524a Abyssal Pine-Teal
BG_GLOW = np.array([32.0, 118.0, 104.0])    # #207668 Luminous Sea-Glass Depth

COL_CORE = np.array([116.0, 198.0, 182.0])  # #74c6b6 Translucent Sea-Glass inner stalk
COL_IVORY = np.array([242.0, 232.0, 212.0]) # #f2e8d4 Warm Alabaster membrane
COL_CORAL = np.array([236.0, 88.0, 56.0])   # #ec5838 Luminous Coral-Vermilion margin
COL_GOLD = np.array([246.0, 186.0, 58.0])   # #f6ba3a Marigold-Gold bioluminescent rim

# Per-run stochastic variation (no fixed seeds)
PHASE_OFF = random.uniform(0.0, math.tau)
ANCHOR_SIDE = random.choice([-1.0, 1.0])  # Golden-ratio off-center anchor (left or right third)
TILT_SEED = random.uniform(-0.22, 0.22)

# Pre-generate 6 nested bryozoan ribbon fronds with distinct hyperbolic pleat harmonics
FRONDS = []
for idx in range(6):
    FRONDS.append(
        {
            "n_u": 140,
            "n_v": 14,
            "radius": 260.0 + idx * 95.0 + random.uniform(-25.0, 25.0),
            "width": 135.0 + idx * 24.0 + random.uniform(-12.0, 12.0),
            "y_base": (idx - 2.4) * 145.0 + random.uniform(-35.0, 35.0),
            "z_base": (idx - 2.5) * 130.0 + random.uniform(-40.0, 40.0),
            "arc_start": random.uniform(0.0, math.tau),
            "arc_span": random.uniform(1.35 * math.pi, 1.85 * math.pi),
            "freq1": random.randint(5, 8),
            "freq2": random.randint(11, 16),
            "freq3": random.randint(21, 29),
            "amp1": random.uniform(44.0, 68.0),
            "amp2": random.uniform(22.0, 36.0),
            "amp3": random.uniform(9.0, 16.0),
            "pitch": random.uniform(-0.48, 0.48),
            "roll": random.uniform(-0.42, 0.42),
            "speed_dir": 1.0 if idx % 2 == 0 else -1.0,
            "coral_bias": random.uniform(0.35, 0.95),
        }
    )

# 3D drifting plankton / spore motes for parallax depth across the expansive negative space
N_MOTES = 420
MOTE_POS = np.column_stack(
    [
        np.random.uniform(-2100.0, 2100.0, N_MOTES),
        np.random.uniform(-1250.0, 1250.0, N_MOTES),
        np.random.uniform(-1300.0, 1100.0, N_MOTES),
    ]
)
MOTE_SIZE = np.random.uniform(4.5, 13.0, N_MOTES)
MOTE_PHASE = np.random.uniform(0.0, math.tau, N_MOTES)
MOTE_KIND = np.random.uniform(0.0, 1.0, N_MOTES)

fx = PostFX(
    bloom=0.24,
    bloom_threshold=0.78,
    tonemap=0.88,
    vignette=0.14,
    grain=0.018,
)


def build_frond_mesh(frond: dict, tau: float, anchor_x: float):
    """
    Generate a 3D hyperbolic differential-growth ribbon mesh (vertices + normals + v_coord).
    Edge growth exponentially increases arc-length with v in [0, 1], producing organic
    multi-frequency ruffled pleats along the outer margin.
    """
    n_u = frond["n_u"]
    n_v = frond["n_v"]
    u = np.linspace(0.0, 1.0, n_u)
    v = np.linspace(0.0, 1.0, n_v)
    U, V = np.meshgrid(u, v, indexing="ij")  # (n_u, n_v)

    theta = frond["arc_start"] + U * frond["arc_span"]
    # Smoothly tapered ribbon ends so each frond looks organic and continuous
    end_taper = np.sin(U * np.pi) ** 0.55

    # Hyperbolic buckling amplitude grows nonlinearly toward the outer margin (V -> 1)
    edge_growth = (V ** 1.65) * end_taper
    wave_t = tau * frond["speed_dir"]

    pleat1 = np.sin(frond["freq1"] * theta + wave_t + PHASE_OFF) * frond["amp1"]
    pleat2 = np.sin(frond["freq2"] * theta - 2.0 * wave_t + 1.3 * PHASE_OFF) * frond["amp2"]
    pleat3 = np.cos(frond["freq3"] * theta + wave_t + 2.1 * PHASE_OFF) * frond["amp3"]

    # Out-of-plane buckling (axial + radial) characteristic of differential line growth
    axial_buckling = (pleat1 + pleat2 + pleat3) * edge_growth
    radial_flare = (
        frond["radius"]
        + V * frond["width"] * (0.55 + 0.45 * end_taper)
        + 0.38 * (pleat1 - 0.5 * pleat2) * (V ** 1.35)
    )

    # Spiral helical drift along the frond axis
    local_x = radial_flare * np.cos(theta)
    local_z = radial_flare * np.sin(theta)
    local_y = (
        (U - 0.5) * 320.0
        + axial_buckling
        + 36.0 * np.sin(2.0 * theta + wave_t) * V
    )

    # Rotate frond by pitch and roll for sculptural 3D nesting
    cp, sp = math.cos(frond["pitch"]), math.sin(frond["pitch"])
    cr, sr = math.cos(frond["roll"]), math.sin(frond["roll"])

    y1 = local_y * cp - local_z * sp
    z1 = local_y * sp + local_z * cp
    x2 = local_x * cr - y1 * sr
    y2 = local_x * sr + y1 * cr

    # Anchor colony asymmetrically at golden-ratio offset
    X = x2 + anchor_x
    Y = y2 + frond["y_base"]
    Z = z1 + frond["z_base"]

    # Compute surface normals via finite differences on the parametric grid
    pts = np.stack([X, Y, Z], axis=-1)  # (n_u, n_v, 3)
    du = np.gradient(pts, axis=0)
    dv = np.gradient(pts, axis=1)
    normals = np.cross(du, dv)
    n_len = np.linalg.norm(normals, axis=-1, keepdims=True)
    normals = normals / np.maximum(n_len, 1e-6)

    return pts, normals, V


def draw_backdrop(tau: float):
    """Draw a rich, luminous deep forest-viridian color-field backdrop before P3D camera."""
    py5.camera()
    py5.hint(py5.DISABLE_DEPTH_TEST)
    py5.no_stroke()
    py5.begin_shape(py5.QUADS)

    w, h = float(SIZE[0]), float(SIZE[1])
    # Subtle breathing luminance shift across the saturated viridian color field
    pulse = 0.5 + 0.5 * math.sin(tau + PHASE_OFF)
    top_l = BG_DEEP * (0.92 + 0.08 * pulse)
    top_r = BG_MID * (0.95 + 0.10 * pulse)
    bot_r = BG_GLOW * (0.85 + 0.12 * pulse)
    bot_l = BG_MID * (0.88 + 0.08 * pulse)

    # Swap horizontal gradient polarity to match the asymmetric anchor side
    if ANCHOR_SIDE > 0:
        top_l, top_r = top_r, top_l
        bot_l, bot_r = bot_r, bot_l

    py5.fill(int(top_l[0]), int(top_l[1]), int(top_l[2]))
    py5.vertex(0, 0)
    py5.fill(int(top_r[0]), int(top_r[1]), int(top_r[2]))
    py5.vertex(w, 0)
    py5.fill(int(bot_r[0]), int(bot_r[1]), int(bot_r[2]))
    py5.vertex(w, h)
    py5.fill(int(bot_l[0]), int(bot_l[1]), int(bot_l[2]))
    py5.vertex(0, h)
    py5.end_shape()


def render_frond_shaded(pts: np.ndarray, normals: np.ndarray, V: np.ndarray, cam_pos: np.ndarray, coral_bias: float):
    """
    Compute physically-inspired translucent shading + depth fog in NumPy and submit
    the frond quads in 10 smooth luminance/color bands via py5.vertices for high speed.
    """
    # Quad centers and averaged normals/V for crisp, fast flat-faceted organic pleats
    p00 = pts[:-1, :-1]
    p10 = pts[1:, :-1]
    p11 = pts[1:, 1:]
    p01 = pts[:-1, 1:]

    centers = 0.25 * (p00 + p10 + p11 + p01)
    n_quad = 0.25 * (normals[:-1, :-1] + normals[1:, :-1] + normals[1:, 1:] + normals[:-1, 1:])
    n_quad = n_quad / np.maximum(np.linalg.norm(n_quad, axis=-1, keepdims=True), 1e-6)
    v_quad = 0.25 * (V[:-1, :-1] + V[1:, :-1] + V[1:, 1:] + V[:-1, 1:])

    # View and lighting vectors
    view_vec = cam_pos[None, None, :] - centers
    dist = np.linalg.norm(view_vec, axis=-1)
    view_dir = view_vec / np.maximum(dist[..., None], 1e-5)

    # Two-sided biological subsurface lighting
    key_dir = np.array([0.45 * -ANCHOR_SIDE, -0.62, 0.64])
    key_dir /= np.linalg.norm(key_dir)
    rim_dir = np.array([-0.55 * -ANCHOR_SIDE, 0.35, -0.75])
    rim_dir /= np.linalg.norm(rim_dir)

    ndotv = np.abs(np.sum(n_quad * view_dir, axis=-1))
    ndotl = np.abs(np.sum(n_quad * key_dir[None, None, :], axis=-1))
    # Subsurface wrap transmission + Fresnel rim glow
    wrap_diff = 0.38 + 0.62 * (ndotl ** 0.85)
    fresnel = (1.0 - ndotv) ** 2.4

    # Color gradient from translucent sea-glass stalk -> warm alabaster body -> coral-vermilion margin -> marigold lip
    t_body = np.clip(v_quad * 1.65, 0.0, 1.0)[..., None]
    t_margin = np.clip((v_quad - 0.52) / 0.42, 0.0, 1.0)[..., None] * coral_bias
    t_lip = np.clip((v_quad - 0.82) / 0.18, 0.0, 1.0)[..., None]

    base = COL_CORE * (1.0 - t_body) + COL_IVORY * t_body
    base = base * (1.0 - t_margin) + COL_CORAL * t_margin
    base = base * (1.0 - t_lip * 0.65) + COL_GOLD * (t_lip * 0.65)

    # Apply diffuse + Fresnel subsurface rim glow
    lit = base * wrap_diff[..., None] + (COL_GOLD * 0.55 + COL_IVORY * 0.45) * (fresnel[..., None] * 0.48)

    # Rich viridian atmospheric depth fog
    fog = np.clip((dist - 1250.0) / 2150.0, 0.0, 0.78)[..., None]
    final_rgb = np.clip(lit * (1.0 - fog) + BG_MID * fog, 0.0, 255.0)

    # Quantize into 18 palette buckets by (v_band, shade_band) for ultra-fast batched P3D drawing
    # Actually we can bin directly by RGB luminance + coral margin (4 v-zones x 5 shade bins = 20 batches)
    v_bin = np.clip((v_quad * 4.0).astype(np.int32), 0, 3)
    s_bin = np.clip(((wrap_diff + fresnel * 0.45 - 0.35) * 4.8).astype(np.int32), 0, 4)
    bucket_id = v_bin * 5 + s_bin

    # Flatten quad corners for fast indexing: (N_quads, 4, 3)
    quads = np.stack([p00, p10, p11, p01], axis=-2).reshape(-1, 4, 3)
    rgb_flat = final_rgb.reshape(-1, 3)
    b_flat = bucket_id.reshape(-1)

    py5.no_stroke()
    for b in range(20):
        mask = b_flat == b
        if not np.any(mask):
            continue
        mean_col = rgb_flat[mask].mean(axis=0)
        py5.fill(int(mean_col[0]), int(mean_col[1]), int(mean_col[2]))
        verts = quads[mask].reshape(-1, 3)
        py5.begin_shape(py5.QUADS)
        py5.vertices(verts)
        py5.end_shape()

    # Crisp luminous bioluminescent rim filament along the outer ruffled edge (v = 1)
    edge_pts = pts[:, -1, :]  # (n_u, 3)
    py5.no_fill()
    py5.stroke(255, 224, 152, 215)
    py5.stroke_weight(3.2)
    py5.begin_shape()
    py5.vertices(edge_pts)
    py5.end_shape()


def draw_motes(tau: float, cam_pos: np.ndarray):
    """Draw drifting 3D bioluminescent spore motes across the negative space for depth parallax."""
    drift_x = np.sin(tau + MOTE_PHASE) * 48.0
    drift_y = np.cos(tau + MOTE_PHASE * 1.3) * 38.0
    drift_z = np.sin(tau * 2.0 + MOTE_PHASE * 0.7) * 32.0

    pos = MOTE_POS + np.column_stack([drift_x, drift_y, drift_z])
    dist = np.linalg.norm(pos - cam_pos[None, :], axis=1)
    fog = np.clip((dist - 900.0) / 2400.0, 0.0, 0.85)

    # Draw as camera-facing tiny diamond quads (batched in 3 color groups)
    py5.no_stroke()
    groups = [
        (MOTE_KIND < 0.55, (242, 232, 212, 165)),  # warm ivory
        ((MOTE_KIND >= 0.55) & (MOTE_KIND < 0.82), (246, 186, 58, 190)),  # marigold gold
        (MOTE_KIND >= 0.82, (236, 98, 66, 175)),  # coral accent
    ]
    for mask, rgba in groups:
        idx = np.where(mask & (fog < 0.82))[0]
        if len(idx) == 0:
            continue
        c = pos[idx]
        r = MOTE_SIZE[idx][:, None]
        # Simple axis-aligned diamond quads in XY plane
        v0 = c + np.hstack([np.zeros_like(r), -r, np.zeros_like(r)])
        v1 = c + np.hstack([r, np.zeros_like(r), np.zeros_like(r)])
        v2 = c + np.hstack([np.zeros_like(r), r, np.zeros_like(r)])
        v3 = c + np.hstack([-r, np.zeros_like(r), np.zeros_like(r)])
        verts = np.stack([v0, v1, v2, v3], axis=1).reshape(-1, 3)
        py5.fill(*rgba)
        py5.begin_shape(py5.QUADS)
        py5.vertices(verts)
        py5.end_shape()


def setup():
    py5.size(*SIZE, py5.P3D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    fx.setup()


def draw():
    phase = ((py5.frame_count - 1) % TOTAL_FRAMES) / float(TOTAL_FRAMES)
    tau = phase * math.tau

    # 1. Full-bleed rich saturated Forest Viridian backdrop
    py5.background(int(BG_DEEP[0]), int(BG_DEEP[1]), int(BG_DEEP[2]))
    draw_backdrop(tau)

    # 2. Smooth 3D Spatial Camera / Depth Traversal (gentle parallax orbit & zoom breath)
    py5.hint(py5.ENABLE_DEPTH_TEST)
    py5.perspective(math.radians(46.0), SIZE[0] / float(SIZE[1]), 40.0, 9000.0)

    # Anchor colony asymmetrically at golden-ratio offset (~ -620 or +620 px in world X)
    anchor_x = ANCHOR_SIDE * 520.0

    orbit_ang = 0.28 * math.sin(tau) + TILT_SEED
    cam_dist = 1780.0 - 240.0 * math.cos(tau)
    cam_x = math.sin(orbit_ang) * cam_dist * 0.55 - ANCHOR_SIDE * 80.0
    cam_y = -110.0 + 185.0 * math.sin(tau + 0.6)
    cam_z = math.cos(orbit_ang) * cam_dist

    look_x = anchor_x * 0.42
    look_y = 20.0 * math.cos(tau)
    look_z = 0.0

    py5.camera(cam_x, cam_y, cam_z, look_x, look_y, look_z, 0.0, 1.0, 0.0)
    cam_pos = np.array([cam_x, cam_y, cam_z], dtype=np.float64)

    # 3. Render 3D drifting plankton motes in the expansive viridian space
    draw_motes(tau, cam_pos)

    # 4. Render all 6 nested differential-growth bryozoan ribbon fronds
    for frond in FRONDS:
        pts, normals, V = build_frond_mesh(frond, tau, anchor_x)
        render_frond_shaded(pts, normals, V, cam_pos, frond["coral_bias"])

    # 5. Subtle PostFX bloom/tonemap/grain
    fx.apply()

    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
