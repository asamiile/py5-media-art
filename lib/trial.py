"""
Trial run: draws the start of a sketch and checks it before the long 4K render.

The sketch runs unchanged and at full size, but in a temporary copy of its folder, and only a few
small frames are kept.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from lib.registry import PROJECT_ROOT

FRAMES = "1-30,60-300:30"  # every frame of the start, then one each half second up to second 5
SECONDS = 120


@contextmanager
def run_copy(name: str, frames: str, seconds: int):
    """``(frames taken, images to fall back on, best first, output lines)``; the files vanish afterwards."""
    with tempfile.TemporaryDirectory(prefix="py5-trial-") as tmp:
        root, out = Path(tmp).resolve() / "root", Path(tmp) / "frames"
        work = root / "sketch" / name
        shutil.copytree(PROJECT_ROOT / "sketch" / name, work, ignore=shutil.ignore_patterns("frames", "*.mp4"))
        (root / "lib").symlink_to(PROJECT_ROOT / "lib")
        out.mkdir()
        before = {path: path.stat().st_mtime_ns for path in work.rglob("*.png")}
        # Second screen: on a Retina screen some P3D sketches fill only a part of the frame.
        env = {**os.environ, "CATALOG_PY5_OPTIONS": "--display=2", "JAVA_TOOL_OPTIONS": "-Dapple.awt.UIElement=true"}
        try:
            done = subprocess.run([sys.executable, str(PROJECT_ROOT / "lib" / "catalog_render.py"),
                                   str(work / "main.py"), str(out), frames],
                                  capture_output=True, text=True, errors="replace", timeout=seconds, env=env)
            output = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        except subprocess.TimeoutExpired as late:  # a sketch that raised an error also hangs until here
            text = b"".join(part for part in (late.stdout, late.stderr) if part).decode(errors="replace")
            output = [line for line in text.splitlines() if line.strip()]
        taken = sorted(out.glob("0*.jpg"))
        saved = [path for path in sorted(work.rglob("*.png")) if before.get(path) != path.stat().st_mtime_ns]
        yield taken, taken[-1:] + saved + list(out.glob("still.jpg")), output


def check_code(source: str) -> list[str]:
    """Mistakes that leave the picture empty without any error message."""
    from lib.output_check import Fault

    errors = [f"`{image}.update_pixels()` does not show what was written to `{image}.np_pixels`: "
            f"use `{image}.update_np_pixels()`"
            for image in sorted(set(re.findall(r"(\w+)\.np_pixels\[", source)))
            if f"{image}.update_pixels()" in source and f"{image}.update_np_pixels()" not in source]
    draw = re.search(r"^def draw\(.*?(?=^\S|\Z)", source, re.M | re.S)
    if not draw or not re.search(r"py5\.P[23]D", source):
        return errors
    after_start = re.sub(r"if py5\.frame_count <=? \d+:\n\s+py5\.background\(", "", draw.group())
    if "py5.background(" in after_start:
        return errors  # a picture cleared in every frame keeps neither light nor depth
    modes = re.findall(r"blend_mode\(py5\.(\w+)\)", draw.group())
    if modes and modes[-1] == "ADD":
        errors.append("draw() ends in `blend_mode(py5.ADD)`: in P2D and P3D the next frame adds the whole picture to itself "
                      "until all is white. End draw() with `py5.blend_mode(py5.BLEND)`")
    hints = re.findall(r"hint\(py5\.(ENABLE|DISABLE)_DEPTH_TEST\)", source)
    if "ADD" in modes and "py5.P3D" in source and (not hints or hints[-1] == "ENABLE"):
        errors.append(Fault("light is added in P3D without clearing the frame, but the depth test is on: depth from earlier frames "
                      "hides new lines and only slivers remain. Call `py5.hint(py5.DISABLE_DEPTH_TEST)` in draw() and leave it off", "keeps_depth"))
    return errors


def check_trial(name: str) -> list[str]:
    from lib.output_check import Fault, check_frames, check_image

    errors = check_code((PROJECT_ROOT / "sketch" / name / "main.py").read_text(encoding="utf-8"))
    with run_copy(name, FRAMES, SECONDS) as (taken, images, output):
        problem = next((line for line in output if re.search(r"\b\w*(Error|Exception)\b", line)), "")
        if problem:
            errors.append(f"the sketch stopped with an error: {problem.strip()[:200]}")
        if len(taken) > 1:
            errors += check_frames(taken)
        elif images:
            errors += [Fault(e.replace(images[0].name, "the picture"), e.kind) for e in check_image(images[0])]
        elif not problem:
            errors.append(f"no frame was drawn within {SECONDS} seconds")
    return errors
