"""
bobbin_lace_braid
-----------------
Pairs of weighted silk and metallic bobbins glide across a smoked-umber linen
field, twisting and crossing into an endless, breathing web of Chantilly-style
braided lace ribbons whose older passes dissolve gently into velvet shadow.

Pure P2D + vectorized NumPy persistent-trail calligraphic ribbon accumulation
with coupled braid-group trajectories, velocity-modulated stroke widths, and
luminous crossing knots.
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
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
FRAMES_DIR = frames_dir(SKETCH_DIR)
DURATION_SEC = 18
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS  # 1080 frames
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE
W, H = float(SIZE[0]), float(SIZE[1])

# Mid-Tone Atmospheric Smoked-Umber Ground + Chalk / Flax / Sage / Gold / Madder Threads
BG_RGB = (62, 56, 52)  # #3e3834 Smoked Umber Linen

# Per-run stochastic parameters (no fixed seeds)
PHASE_SEED = random.uniform(0.0, math.tau)
FLOW_TILT = math.radians(random.uniform(-22.0, 22.0))
BRAID_FREQ_A = random.uniform(2.6, 3.8)
BRAID_FREQ_B = random.uniform(4.4, 6.2)

# Build 260 paired bobbin strands (520 active threads) arranged across the full 4K field
# Each pair (a, b) orbits a shared guide path while twisting around each other
N_PAIRS = 260
N_STRANDS = N_PAIRS * 2

# Roles: 0 = Silk Chalk (dominant), 1 = Warm Flax, 2 = Misty Sage, 3 = Honey Gold, 4 = Rose Madder, 5 = Deep Shadow
pair_idx = np.arange(N_PAIRS)
strand_pair = np.repeat(pair_idx, 2)
strand_sign = np.tile(np.array([-1.0, 1.0]), N_PAIRS)

# Distribute pairs uniformly across a tilted full-bleed lattice with slight organic jitter
n_cols = 20
n_rows = 13  # 20 * 13 = 260 pairs
gx = (pair_idx % n_cols + 0.5) / n_cols * W + np.random.uniform(-65.0, 65.0, N_PAIRS)
gy = (pair_idx // n_cols + 0.5) / n_rows * H + np.random.uniform(-55.0, 55.0, N_PAIRS)

# Guide carrier positions (per pair)
pair_x = gx.copy()
pair_y = gy.copy()
pair_dir = np.where((pair_idx % 2) == 0, 1.0, -1.0)  # Diagonal counter-traveling bobbins
pair_speed = np.random.uniform(3.8, 6.8, N_PAIRS)
pair_twist_rate = np.random.uniform(0.055, 0.115, N_PAIRS) * np.random.choice([-1.0, 1.0], N_PAIRS)
pair_twist_amp = np.random.uniform(16.0, 42.0, N_PAIRS)
pair_twist_phase = np.random.uniform(0.0, math.tau, N_PAIRS)
pair_base_w = np.random.uniform(4.2, 8.8, N_PAIRS)

# Assign thread palette roles (60% chalk/flax, 25% sage/shadow, 15% honey-gold/rose-madder)
r_pick = np.random.uniform(0.0, 1.0, N_STRANDS)
strand_role = np.zeros(N_STRANDS, dtype=np.int32)
strand_role[(r_pick >= 0.34) & (r_pick < 0.60)] = 1  # Warm Flax
strand_role[(r_pick >= 0.60) & (r_pick < 0.78)] = 2  # Misty Sage
strand_role[(r_pick >= 0.78) & (r_pick < 0.87)] = 5  # Deep Espresso Under-shadow
strand_role[(r_pick >= 0.87) & (r_pick < 0.95)] = 3  # Burnished Honey-Gold
strand_role[r_pick >= 0.95] = 4                      # Muted Rose-Madder

ROLE_COLORS = {
    0: (239, 233, 220, 165),  # #efe9dc Unbleached Silk Chalk
    1: (207, 196, 176, 150),  # #cfc4b0 Warm Flax
    2: (137, 168, 157, 155),  # #89a89d Misty Sage-Celadon
    3: (232, 168, 70, 185),   # #e8a846 Burnished Honey-Gold
    4: (214, 110, 86, 175),   # #d66e56 Muted Rose-Madder
    5: (36, 31, 28, 140),     # #241f1c Deep Espresso Shadow
}

# Previous strand positions for continuous ribbon quads
prev_sx = None
prev_sy = None
sim_time = 0.0
initial_state = None


def snapshot_state():
    return (
        pair_x.copy(),
        pair_y.copy(),
        pair_twist_phase.copy(),
        None if prev_sx is None else prev_sx.copy(),
        None if prev_sy is None else prev_sy.copy(),
        sim_time,
    )


def restore_state(state):
    global pair_x, pair_y, pair_twist_phase, prev_sx, prev_sy, sim_time
    pair_x, pair_y, pair_twist_phase, prev_sx, prev_sy, sim_time = (
        state[0].copy(),
        state[1].copy(),
        state[2].copy(),
        None if state[3] is None else state[3].copy(),
        None if state[4] is None else state[4].copy(),
        state[5],
    )


def compute_strand_positions(t: float):
    """Return current (sx, sy, nx, ny, half_w, crossing_mask) for all 520 bobbin threads."""
    global pair_x, pair_y, pair_twist_phase

    # Normalized coordinates for smooth curl-braid flow field
    ux = pair_x / W * math.tau
    uy = pair_y / H * math.tau

    # Coupled diagonal bobbin drift + harmonic lace-lattice streamfunction
    ca, sa = math.cos(FLOW_TILT), math.sin(FLOW_TILT)
    base_vx = (ca * 0.82 - sa * 0.57 * pair_dir) * pair_speed
    base_vy = (sa * 0.82 + ca * 0.57 * pair_dir) * pair_speed

    # Organic serpentine curl modulation (braids open into diamond tulle & tighten into tapes)
    swirl_x = (
        math.sin(t * 0.45 + PHASE_SEED) * 2.1 * np.sin(uy * BRAID_FREQ_A + t * 0.55)
        + 1.8 * np.cos(ux * BRAID_FREQ_B - uy * 1.5 - t * 0.4)
    )
    swirl_y = (
        math.cos(t * 0.42 + PHASE_SEED) * 2.1 * np.cos(ux * BRAID_FREQ_A - t * 0.5)
        + 1.8 * np.sin(uy * BRAID_FREQ_B + ux * 1.5 + t * 0.35)
    )

    vx = base_vx + swirl_x
    vy = base_vy + swirl_y

    pair_x = pair_x + vx
    pair_y = pair_y + vy
    pair_twist_phase = pair_twist_phase + pair_twist_rate * (0.75 + 0.45 * np.sin(t * 0.6 + ux))

    # Seamless toroidal wrap with margin so ribbons never leave visible wrap scars
    margin = 60.0
    wrapped = (
        (pair_x < -margin) | (pair_x > W + margin) | (pair_y < -margin) | (pair_y > H + margin)
    )
    pair_x = np.where(pair_x < -margin, pair_x + W + 2 * margin, pair_x)
    pair_x = np.where(pair_x > W + margin, pair_x - W - 2 * margin, pair_x)
    pair_y = np.where(pair_y < -margin, pair_y + H + 2 * margin, pair_y)
    pair_y = np.where(pair_y > H + margin, pair_y - H - 2 * margin, pair_y)

    # Tangent and perpendicular normal for each pair
    spd = np.maximum(np.hypot(vx, vy), 1e-4)
    tx = vx / spd
    ty = vy / spd
    px = -ty
    py = tx

    # Bobbin twist offset: the two threads in each pair weave sinusoidally around their guide path
    twist_sin = np.sin(pair_twist_phase)
    twist_cos = np.cos(pair_twist_phase)
    # Modulate braid width gently so lace swells and pinches into calligraphic knots
    amp_mod = pair_twist_amp * (0.55 + 0.55 * np.sin(ux * 1.3 + uy * 1.1 + t * 0.7))
    offset = np.repeat(twist_sin * amp_mod, 2) * strand_sign

    sx = np.repeat(pair_x, 2) + np.repeat(px, 2) * offset
    sy = np.repeat(pair_y, 2) + np.repeat(py, 2) * offset

    # Calligraphic width varies with twist depth (front thread thicker, back thread finer)
    depth_scale = 0.55 + 0.65 * (0.5 + 0.5 * np.repeat(twist_cos, 2) * strand_sign)
    half_w = np.repeat(pair_base_w, 2) * depth_scale * 0.5

    # Detect bobbin crossing points (|twist_sin| < 0.12) to place luminous stitch knots
    crossing = np.abs(twist_sin) < 0.11

    return sx, sy, np.repeat(px, 2), np.repeat(py, 2), half_w, np.repeat(wrapped, 2), crossing


def step_and_draw(substeps: int = 1):
    """Advance simulation by `substeps` and render batched calligraphic lace ribbons."""
    global prev_sx, prev_sy, sim_time

    py5.no_stroke()
    for _ in range(substeps):
        sim_time += 1.0 / FPS
        sx, sy, nx, ny, half_w, wrapped, crossing = compute_strand_positions(sim_time)

        if prev_sx is not None:
            # Skip segments that just wrapped across screen edges
            dx = sx - prev_sx
            dy = sy - prev_sy
            seg_len = np.hypot(dx, dy)
            valid = (~wrapped) & (seg_len > 0.2) & (seg_len < 120.0)

            # Segment-local perpendicular normal for crisp ribbon thickness
            snx = -dy / np.maximum(seg_len, 1e-4)
            sny = dx / np.maximum(seg_len, 1e-4)

            # Draw ribbons grouped by palette role (shadow first, then silk/flax/sage, then accents)
            for role in (5, 2, 1, 0, 4, 3):
                mask = valid & (strand_role == role)
                if not np.any(mask):
                    continue
                x0 = prev_sx[mask]
                y0 = prev_sy[mask]
                x1 = sx[mask]
                y1 = sy[mask]
                ox = snx[mask] * half_w[mask]
                oy = sny[mask] * half_w[mask]

                # Quad corners: (N, 4, 2) -> (4*N, 2)
                q0 = np.column_stack([x0 - ox, y0 - oy])
                q1 = np.column_stack([x0 + ox, y0 + oy])
                q2 = np.column_stack([x1 + ox, y1 + oy])
                q3 = np.column_stack([x1 - ox, y1 - oy])
                verts = np.stack([q0, q1, q2, q3], axis=1).reshape(-1, 2)

                py5.fill(*ROLE_COLORS[role])
                py5.begin_shape(py5.QUADS)
                py5.vertices(verts)
                py5.end_shape()

            # Luminous stitch-knot pips at bobbin crossings
            c_idx = np.where(crossing & (~wrapped[::2]))[0]
            if len(c_idx) > 0:
                cx = pair_x[c_idx]
                cy = pair_y[c_idx]
                r = pair_base_w[c_idx] * 0.52
                v0 = np.column_stack([cx, cy - r])
                v1 = np.column_stack([cx + r, cy])
                v2 = np.column_stack([cx, cy + r])
                v3 = np.column_stack([cx - r, cy])
                kverts = np.stack([v0, v1, v2, v3], axis=1).reshape(-1, 2)
                py5.fill(245, 232, 198, 130)
                py5.begin_shape(py5.QUADS)
                py5.vertices(kverts)
                py5.end_shape()

        prev_sx = sx
        prev_sy = sy


def setup():
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    py5.background(*BG_RGB)


def draw():
    # Ensure P2D never flashes gray on frame 2 (per py5-templates.md) and pre-warm frame 1-2
    py5.blend_mode(py5.BLEND)
    py5.rect_mode(py5.CORNER)

    global initial_state
    if py5.frame_count <= 2:
        py5.background(*BG_RGB)
        if py5.frame_count == 1:
            initial_state = snapshot_state()
        else:
            restore_state(initial_state)
        # Pre-warm 65 woven passes so frames 1 and 2 match seamlessly with zero gray flash
        for i in range(65):
            if i % 8 == 0:
                py5.no_stroke()
                py5.fill(BG_RGB[0], BG_RGB[1], BG_RGB[2], 14)
                py5.rect(0, 0, W, H)
            step_and_draw(substeps=1)
        if py5.frame_count == 2:
            step_and_draw(substeps=2)
    else:
        # Gentle translucent ground decay so trails persist and dissolve into velvet shadow
        py5.no_stroke()
        py5.fill(BG_RGB[0], BG_RGB[1], BG_RGB[2], 7)
        py5.rect(0, 0, W, H)
        step_and_draw(substeps=2)

    py5.blend_mode(py5.BLEND)
    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
