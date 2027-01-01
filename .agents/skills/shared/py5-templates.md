# py5 Templates

Shared implementation templates for py5 media art sketches.

## Still Image

```python
from pathlib import Path
import sys
import py5

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from lib.paths import sketch_dir
from lib.preview import maybe_save_exit_on_frame, preview_filename
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
PREVIEW_FRAME = 60
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE


def setup():
    py5.size(*SIZE)
    py5.pixel_density(1)  # Capping density at 1x prevents extreme Retina-doubled rendering loads
    # Initialize canvas with the brief's background polarity


def draw():
    # Pure visual drawing logic across the full 3840x2160 canvas (zero py5.text)
    maybe_save_exit_on_frame(PREVIEW_FRAME, SKETCH_DIR, filename=PREVIEW_FILENAME)


py5.run_sketch()
```

## Animation

```python
from pathlib import Path
import random
import sys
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
DURATION_SEC = random.randint(15, 30)  # 15-30s (never lock to 12s / 720 frames)
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS
PREVIEW_FILENAME = preview_filename(work_name=WORK_NAME)
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE


def setup():
    py5.size(*SIZE)
    py5.pixel_density(1)  # Capping density at 1x prevents extreme Retina-doubled rendering loads
    FRAMES_DIR.mkdir(exist_ok=True)


def draw():
    # Pure visual drawing logic across the full 3840x2160 canvas (zero py5.text)
    step_animation_frame(
        SKETCH_DIR,
        FRAMES_DIR,
        fps=FPS,
        total_frames=TOTAL_FRAMES,
        preview_name=PREVIEW_FILENAME,
    )


py5.run_sketch()
```

## Shader (optional)

GLSL shaders are an optional tool: a finishing pass (`PostFX`: bloom, tone map, grain...) and GPU fragment-shader fields. They need `py5.P2D`/`py5.P3D`. Usage, when to use / avoid, and gotchas: `.agents/skills/shared/shaders.md`.

```python
from lib.shaders import PostFX

fx = PostFX(bloom=0.8, tonemap=1.0, grain=0.03)

def setup():
    py5.size(*SIZE, py5.P2D)
    py5.pixel_density(1)
    fx.setup()

def draw():
    # drawing logic
    fx.apply()  # last step before maybe_save_exit_on_frame / step_animation_frame
```

## Notes

- Prefer helpers in `lib/`: `lib.paths.sketch_dir`, `lib.sizes.get_sizes`, `lib.preview`, and `lib.animation`.
- Save previews with `{work_name}.png` (`preview_filename(work_name=WORK_NAME)`).
- Explicitly call `maybe_save_exit_on_frame()` or `step_animation_frame()` so continuous runs do not leave sketch processes running.
- Animation works save sequential PNGs to `frames/` and compile `{work_name}.mp4` with ffmpeg, then remove `frames/`.
- MP4 files are generated outputs; do not commit them. After commit, they are moved to Google Drive (`.agents/skills/shared/drive-upload.md`).
- Do not fix random seed; results should vary each run.
- On Retina, after `py5.load_np_pixels()`, get actual size from `py5.np_pixels.shape[:2]`.

### Mistakes that leave the picture empty or white

Found in about 60 finished works. None of them prints an error; `scripts/check_output.py --trial` finds the result.

- **`blend_mode(ADD)` still on at the end of `draw()`** in P2D/P3D without `background()`: the next frame adds the whole picture to itself until all is white. End `draw()` with `py5.blend_mode(py5.BLEND)`, and draw a fading full-screen `rect` in `BLEND`, never in `ADD`.
- **`background()` only in `setup()`** in P2D/P3D: the second frame starts from a gray picture, which flashes. Call it in `draw()` while `py5.frame_count <= 2`.
- **Depth test in P3D without `background()`**: a full-screen `rect` hides what is behind it, and depth kept from earlier frames hides new lines, so that only slivers remain. For light drawn with `ADD`, call `py5.hint(py5.DISABLE_DEPTH_TEST)` in `draw()` and leave it off.
- **`py5.scale(k)` in P3D thickens points and lines too**: at `scale(35)` a 2.5 px dot becomes about 90 px and everything melts into one blob. Use `stroke_weight(px / k)`.
- **`reset_matrix()` before the fading `rect` in P3D** moves it out of view, so nothing ever fades. Draw the `rect` before any `translate`, without `reset_matrix()`.
- **`py5.camera(...)` is still set when the next frame starts**: the fading `rect` then covers only a slanted part and old pictures stay. Call `py5.camera()` without arguments before it.
- **Settings stay on for the next frame**: `rect_mode(CENTER)` left on makes the fading `rect(0, 0, width, height)` cover a quarter only. Set `rect_mode(CORNER)` before it.
- **Random hues in `ADD`** add up to white or gray, and so does high alpha where many lines cross: take the hue from speed, place or group, and lower alpha to 5-30% for thousands of overlapping lines.
- **`img.np_pixels` needs `img.update_np_pixels()`**; `img.update_pixels()` shows nothing.
- **`py5.height` or `py5.width` at the top of the file** is 100, before `size()` runs: use `SIZE`.
- **`py5.os_noise()` goes from -1 to 1, `py5.noise()` from 0 to 1**: a wrong `- 0.5` pushes everything out of the picture.
- **Points and lines of 1-2 px with low alpha** disappear. At 4K use at least 4 px, or alpha above a third.
- **Pixel distances made for 1080p** (`radius = 300`) are tiny at 4K: derive them from `SIZE`.
- **`pos[index] += move` with repeated indices** keeps only the last value: use `np.add.at`.
