"""
magnetite_ridge_swell
---------------------
A dark basin of liquid magnetite tilted into an endless receding horizon, where
a rising magnetic field lifts oiled graphite swells into sharp Rosensweig peaks
and braided labyrinth ridges before subsiding into stillness.

Raymarched ferrofluid heightfield in GLSL with Fresnel mercury-silver reflections
and a single restrained copper-amber grazing accent, finished with subtle PostFX.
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
from lib.shaders import PostFX, draw_fullscreen, load_shader
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
FRAMES_DIR = frames_dir(SKETCH_DIR)
DURATION_SEC = 20
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS  # 1200 frames, 4-act evolution
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE

# Per-run stochastic parameters (no fixed seeds)
SEED = random.uniform(10.0, 950.0)
STRATA_TILT = math.radians(random.uniform(7.0, 16.0)) * random.choice([-1.0, 1.0])

field_shader = None
fx = PostFX(
    bloom=0.32,
    bloom_threshold=0.72,
    tonemap=0.85,
    vignette=0.16,
    grain=0.022,
)


def setup():
    global field_shader
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    field_shader = load_shader(SKETCH_DIR / "magnetite_ridge_swell.glsl")
    fx.setup()


def draw():
    progress = (py5.frame_count - 1) / float(max(TOTAL_FRAMES - 1, 1))
    draw_fullscreen(
        field_shader,
        progress=progress,
        seed=SEED,
        strataTilt=STRATA_TILT,
    )
    fx.apply()
    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
