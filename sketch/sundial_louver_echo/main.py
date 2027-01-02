"""
sundial_louver_echo
-------------------
EXPERIMENT slot: A sunlit cadmium-gold architectural wall crossed by three
invisible rotating louver screens whose overlapping penumbras beat in
poly-rhythmic shadow interference, opening and closing crisp parallelograms
of chromatic sunlight.

Analytic 3-screen optical louver shadow-casting with finite-sun penumbra
softness, grazing chromatic dispersion, and trowel-stucco wall relief in GLSL.
"""

from pathlib import Path
import math
import random
import sys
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
DURATION_SEC = 17
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS  # 1020 frames, seamless poly-rhythmic loop
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE

# Per-run stochastic parameters (no fixed seeds)
SEED = random.uniform(10.0, 950.0)
a0 = random.uniform(0.15, 0.65)
BASE_ANGLES = (
    a0,
    a0 + random.uniform(0.95, 1.25),
    a0 + random.uniform(2.05, 2.35),
)
BASE_FREQS = (
    random.uniform(2.6, 3.4),
    random.uniform(3.6, 4.6),
    random.uniform(1.8, 2.5),
)

field_shader = None


def setup():
    global field_shader
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    field_shader = load_shader(SKETCH_DIR / "sundial_louver_echo.glsl")


def draw():
    phase = ((py5.frame_count - 1) % TOTAL_FRAMES) / float(TOTAL_FRAMES)
    draw_fullscreen(
        field_shader,
        phase=phase,
        seed=SEED,
        baseAngles=BASE_ANGLES,
        baseFreqs=BASE_FREQS,
    )
    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
