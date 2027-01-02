"""
codec_slip_plates
-----------------
A three-color Risograph press sheet whose subdivided digital video macroblocks
slip out of register as sweeping synchronization wavefronts shear across the paper.

Multi-scale quadtree macroblock subdivision and 2D DCT basis quantization in GLSL,
rendered as three temporally lagged subtractive spot-ink plates (Federal Indigo,
Peacock Teal, and Fluorescent Coral) on warm oatmeal newsprint paper.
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
DURATION_SEC = 18
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS  # 1080 frames, seamless loop
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE

# Per-run stochastic parameters (no fixed seeds)
SEED = random.uniform(10.0, 950.0)
WAVE_ANGLE = math.radians(random.uniform(18.0, 34.0)) * random.choice([-1.0, 1.0])
BASE_MISREG_T = (random.uniform(-0.022, 0.022), random.uniform(-0.022, 0.022))
BASE_MISREG_C = (random.uniform(-0.026, 0.026), random.uniform(-0.026, 0.026))

field_shader = None


def setup():
    global field_shader
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    FRAMES_DIR.mkdir(exist_ok=True)
    field_shader = load_shader(SKETCH_DIR / "codec_slip_plates.glsl")


def draw():
    phase = ((py5.frame_count - 1) % TOTAL_FRAMES) / float(TOTAL_FRAMES)
    draw_fullscreen(
        field_shader,
        phase=phase,
        seed=SEED,
        waveAngle=WAVE_ANGLE,
        baseMisregT=BASE_MISREG_T,
        baseMisregC=BASE_MISREG_C,
    )
    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
