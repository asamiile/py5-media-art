"""
Checks a rendered work for faults the user has reported: a blank frame, a sudden flash, a
white (or gray, or black) moment when playback starts, a picture of twice the intended size, a README
that lacks what the YouTube description needs. It does not judge beauty.

The question is whether the picture appears as its author meant it. A work that means to begin with an
empty page or to stay almost empty says so in main.py, and the finding is then reported, not failed:

    INTENT = {"empty_start": "a blank sheet for one second, before the first line"}

Thresholds: of 182 picked previews none has contrast < 2 and one is > 97% empty;
29 and 40 of 580 unpicked previews do.
"""

from __future__ import annotations

import ast
from pathlib import Path

import cv2
import numpy as np

from lib.registry import PROJECT_ROOT
from lib.sizes import OUTPUT_SIZE

MIN_CONTRAST = 2.0
MAX_EMPTY = 0.97
MAX_WHITE = 0.7
MAX_FLASH = 70.0  # change of mean luminance (0-255) within half a second
SAMPLES_PER_SECOND = 4
BRIGHT = 150.0  # an empty frame brighter than this is seen as white
MAX_START_JUMP = 12.0  # change of mean luminance right after a flat frame in the first second


INTENTS = {"empty_start", "mostly_empty", "mostly_white", "keeps_depth"}


class Fault(str):
    """A message; ``kind`` names the intent that explains it, "" if none can."""

    kind = ""

    def __new__(cls, text: str, kind: str = "") -> "Fault":
        fault = super().__new__(cls, text)
        fault.kind = kind
        return fault


def declared_intent(name: str) -> dict[str, str]:
    """``INTENT`` of a sketch: ``{kind: reason}``. Kinds that do not exist or have no reason do not count."""
    path = PROJECT_ROOT / "sketch" / name / "main.py"
    if not path.exists():
        return {}
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "INTENT" for t in node.targets):
                found = ast.literal_eval(node.value)
                return {k: v for k, v in found.items() if k in INTENTS and isinstance(v, str) and v.strip()}
    except (SyntaxError, ValueError, AttributeError):
        pass
    return {}


def split_intended(name: str, problems: list[str]) -> tuple[list[str], list[str]]:
    """``(faults, findings that the work declared as intended)``"""
    intent = declared_intent(name)
    faults, intended = [], []
    for problem in problems:
        reason = intent.get(getattr(problem, "kind", ""))
        if reason:
            intended.append(f"{problem} (intended: {reason})")
        else:
            faults.append(problem)
    return faults, intended


def _gray(image: np.ndarray) -> np.ndarray:
    small = cv2.resize(image, (480, 270), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float64)


def _is_blank(gray: np.ndarray) -> bool:
    detail = cv2.blur((gray - cv2.blur(gray, (15, 15))) ** 2, (15, 15))
    return gray.std() < MIN_CONTRAST or (detail < 4).mean() > MAX_EMPTY


def _is_burnt(image: np.ndarray) -> bool:
    """Pure white over most of the picture: light added until it clips. Published stills stay below 56%."""
    return float((image.min(axis=2) >= 250).mean()) > MAX_WHITE


def check_image(path: Path) -> list[str]:
    image = cv2.imread(str(path), cv2.IMREAD_REDUCED_COLOR_4)
    if image is None:
        return [f"{path.name} cannot be read"]
    errors = check_size(image.shape[1] * 4, image.shape[0] * 4, path.name)  # read at a quarter of its size
    return errors + [Fault(f"{path.name} is (almost) blank", "mostly_empty")] if _is_blank(_gray(image)) else errors + (
        [Fault(f"{path.name} is burnt out: almost all of it is pure white", "mostly_white")] if _is_burnt(image) else [])


def _start_problem(frames: list[tuple[float, float, float]]) -> str:
    """
    ``frames``: brightness, contrast and median of every frame at the start. An empty frame that suddenly
    turns into the picture is seen as a flash; a slow fade from a dark color passes. A bright empty frame
    passes only when it is the background that the picture is then drawn on (204 is the gray of a canvas
    that py5 never drew on).
    """
    _, last_contrast, background = frames[-1]
    for i, (mean, contrast, _) in enumerate(frames[:-1]):
        if contrast >= MIN_CONTRAST:
            continue
        after = [later[0] for later in frames[i + 1:i + 3]]
        drawn_on = last_contrast >= MIN_CONTRAST and abs(background - mean) < 6
        if mean > BRIGHT and not drawn_on:
            return f"shows an empty bright frame (brightness {mean:.0f}) at the start, frame {i + 1}"
        if max(abs(later - mean) for later in after) > MAX_START_JUMP:
            color = "white" if mean > 240 else "black" if mean < 15 else "one plain color"
            return f"is {color} until frame {i + 1}, then jumps to the picture (brightness {mean:.0f} to {after[-1]:.0f})"
    return ""


def _stats(gray: np.ndarray) -> tuple[float, float, float]:
    return float(gray.mean()), float(gray.std()), float(np.median(gray))


def check_frames(paths: list[Path]) -> list[str]:
    """The frames of a trial run: the start frame by frame, then samples (files named by frame number)."""
    grays = {int(path.stem): _gray(cv2.imread(str(path))) for path in paths}
    start = [_stats(gray) for number, gray in grays.items() if number <= 30]
    problem = _start_problem(start) if start else ""
    errors = [Fault(f"the sketch {problem}", "empty_start")] if problem else []
    last = max(grays)
    if _is_blank(grays[last]):
        errors.append(Fault(f"the sketch is still (almost) empty at frame {last}", "mostly_empty"))
    elif _is_burnt(cv2.imread(str(next(path for path in paths if int(path.stem) == last)))):
        errors.append(Fault(f"the sketch is burnt out at frame {last}: almost all of it is pure white", "mostly_white"))
    return errors


def check_start(source: str, name: str) -> list[str]:
    """Every frame of a video's first second."""
    video = cv2.VideoCapture(source)
    count = round(video.get(cv2.CAP_PROP_FPS) or 60) + 2
    frames = []
    while len(frames) < count:
        ok, frame = video.read()
        if not ok:
            break
        frames.append(_stats(_gray(frame)))
    video.release()
    if not frames:
        return [f"{name} cannot be read"]
    problem = _start_problem(frames)
    return [Fault(f"{name} {problem}", "empty_start")] if problem else []


def check_video(path: Path) -> list[str]:
    video = cv2.VideoCapture(str(path))
    fps = video.get(cv2.CAP_PROP_FPS) or 60
    size_errors = check_size(int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)), path.name)
    step = max(1, round(fps / SAMPLES_PER_SECOND))
    luminance, blank, index = [], 0, 0
    while video.grab():
        if index % step == 0:
            ok, frame = video.retrieve()
            if ok:
                gray = _gray(frame)
                luminance.append(gray.mean())
                blank += _is_blank(gray)
        index += 1
    video.release()
    if not luminance:
        return [f"{path.name} cannot be read"]
    errors = size_errors + check_start(str(path), path.name)
    if blank / len(luminance) > 0.25:
        errors.append(Fault(f"{path.name} is (almost) blank for {blank / len(luminance):.0%} of its length", "mostly_empty"))
    lag = max(1, SAMPLES_PER_SECOND // 2)
    values = np.array(luminance)
    jumps = np.abs(values[lag:] - values[:-lag])
    if len(jumps) and jumps.max() > MAX_FLASH:
        errors.append(f"{path.name} flashes at {jumps.argmax() / SAMPLES_PER_SECOND:.1f}s "
                      f"(brightness changes by {jumps.max():.0f}/255 in half a second)")
    return errors


def check_size(width: int, height: int, name: str) -> list[str]:
    """Twice the intended size means the Retina factor was applied, which also breaks the picture of P3D works."""
    if max(width, height) > max(OUTPUT_SIZE):
        return [f"{name} is {width}x{height}, larger than {max(OUTPUT_SIZE)}: call py5.pixel_density(1) after py5.size()"]
    return []


def check_output(name: str) -> list[str]:
    folder = PROJECT_ROOT / "sketch" / name
    preview, video, readme = folder / f"{name}.png", folder / f"{name}.mp4", folder / "README.md"
    errors = check_image(preview) if preview.exists() else [f"{preview.name} is missing"]
    if video.exists():
        errors += check_video(video)
    if readme.exists() and "- **Theme**:" not in readme.read_text(encoding="utf-8"):
        errors.append("README.md has no `- **Theme**:` line (the YouTube description is built from it)")
    return errors
