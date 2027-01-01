"""
Checks a rendered work for faults the user has reported: a blank frame, a sudden flash, a README
that lacks what the YouTube description needs. It does not judge beauty.

Thresholds: of 182 picked previews none has contrast < 2 and one is > 97% empty;
29 and 40 of 580 unpicked previews do.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from lib.registry import PROJECT_ROOT

MIN_CONTRAST = 2.0
MAX_EMPTY = 0.97
MAX_FLASH = 70.0  # change of mean luminance (0-255) within half a second
SAMPLES_PER_SECOND = 4


def _gray(image: np.ndarray) -> np.ndarray:
    small = cv2.resize(image, (480, 270), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float64)


def _is_blank(gray: np.ndarray) -> bool:
    detail = cv2.blur((gray - cv2.blur(gray, (15, 15))) ** 2, (15, 15))
    return gray.std() < MIN_CONTRAST or (detail < 4).mean() > MAX_EMPTY


def check_image(path: Path) -> list[str]:
    image = cv2.imread(str(path), cv2.IMREAD_REDUCED_COLOR_4)
    if image is None:
        return [f"{path.name} cannot be read"]
    return [f"{path.name} is (almost) blank"] if _is_blank(_gray(image)) else []


def check_video(path: Path) -> list[str]:
    video = cv2.VideoCapture(str(path))
    fps = video.get(cv2.CAP_PROP_FPS) or 60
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
    errors = []
    if blank / len(luminance) > 0.25:
        errors.append(f"{path.name} is (almost) blank for {blank / len(luminance):.0%} of its length")
    lag = max(1, SAMPLES_PER_SECOND // 2)
    values = np.array(luminance)
    jumps = np.abs(values[lag:] - values[:-lag])
    if len(jumps) and jumps.max() > MAX_FLASH:
        errors.append(f"{path.name} flashes at {jumps.argmax() / SAMPLES_PER_SECOND:.1f}s "
                      f"(brightness changes by {jumps.max():.0f}/255 in half a second)")
    return errors


def check_output(name: str) -> list[str]:
    folder = PROJECT_ROOT / "sketch" / name
    preview, video, readme = folder / f"{name}.png", folder / f"{name}.mp4", folder / "README.md"
    errors = check_image(preview) if preview.exists() else [f"{preview.name} is missing"]
    if video.exists():
        errors += check_video(video)
    if readme.exists() and "- **Theme**:" not in readme.read_text(encoding="utf-8"):
        errors.append("README.md has no `- **Theme**:` line (the YouTube description is built from it)")
    return errors
