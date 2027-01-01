"""
Run one sketch and keep only a few small frames of it, for the catalog and the trial run
(lib/catalog.py, lib/trial.py).

    python lib/catalog_render.py MAIN_PY OUT_DIR FRAMES        # FRAMES: 1-30,60-300:30

MAIN_PY must be a copy: a sketch deletes and writes files next to itself. Frames are taken after
``draw``; the sketch's own frame files, ffmpeg and shell commands are skipped. It ends after the
last frame. ``still.jpg`` is the newest of a few early frames, for a sketch that ends or hangs before.
"""

from __future__ import annotations

import inspect
import os
import runpy
import subprocess
import sys
from pathlib import Path

from PIL import Image

MAX_SIDE = 320


def frame_numbers(text: str) -> set[int]:
    numbers: set[int] = set()
    for part in text.split(","):
        span, _, step = part.partition(":")
        first, _, last = span.partition("-")
        numbers |= set(range(int(first), int(last or first) + 1, int(step or 1)))
    return numbers


def main() -> None:
    main_py, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    wanted = frame_numbers(sys.argv[3])
    early = {1, 10, 30, 60, 90}
    save = Image.Image.save

    def keep(number: int, get_image) -> None:
        if number in wanted or number in early:
            image = get_image().convert("RGB")
            image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.BOX)
            for name in [f"{number:05}.jpg"] * (number in wanted) + ["still.jpg"] * (number in early):
                save(image, out / name, quality=92)
        if number >= max(wanted):
            os._exit(0)

    def skip(args="", *_, **__):
        return subprocess.CompletedProcess(args, 0, b"", b"")

    subprocess.run = subprocess.call = subprocess.check_call = skip
    os.system = lambda *_: 0

    # Works made with Pillow alone save each frame themselves.
    counter = iter(range(1, 10**9))

    def save_image(image, target, *args, **kwargs):
        if "frame" in Path(str(target)).stem:
            return keep(next(counter), lambda: image)
        return save(image, target, *args, **kwargs)

    Image.Image.save = save_image

    import py5

    run_sketch = py5.run_sketch

    def run(*args, **kwargs):
        space = inspect.currentframe().f_back.f_globals
        draw = space.get("draw")

        def pixels() -> Image.Image:
            py5.load_np_pixels()
            return Image.fromarray(py5.np_pixels[:, :, 1:].copy())

        def draw_and_keep():
            if draw:
                draw()
            keep(py5.frame_count, pixels)

        space["draw"] = draw_and_keep
        # On a Retina screen some P3D sketches fill only a part of the frame: use the second screen if there is one.
        kwargs["py5_options"] = [*(kwargs.get("py5_options") or []), *os.environ.get("CATALOG_PY5_OPTIONS", "").split()]
        # py5 looks for setup and draw where it is called from, so call it from the sketch's own module.
        space |= {"_run": run_sketch, "_args": args, "_kwargs": kwargs}
        exec("_run(*_args, **_kwargs)", space)

    py5.run_sketch = run
    save_frame = py5.save_frame
    py5.save_frame = lambda name, *a, **k: None if "frame" in str(name) else save_frame(name, *a, **k)
    sys.path.insert(0, str(main_py.parents[2]))
    os.chdir(main_py.parent)
    sys.argv = [str(main_py)]
    runpy.run_path(str(main_py), run_name="__main__")


if __name__ == "__main__":
    main()
