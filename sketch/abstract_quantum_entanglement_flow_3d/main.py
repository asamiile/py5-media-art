from pathlib import Path
import shutil
import subprocess
import sys
import py5
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from lib.paths import sketch_dir
from lib.preview import preview_filename
from lib.sizes import get_sizes

SKETCH_DIR = sketch_dir(__file__)
WORK_NAME = SKETCH_DIR.name
FRAMES_DIR = SKETCH_DIR / "frames"
DURATION_SEC = 10
FPS = 60
TOTAL_FRAMES = DURATION_SEC * FPS
PREVIEW_FILENAME = f"{WORK_NAME}_p1.png"
PREVIEW_SIZE, OUTPUT_SIZE, _ = get_sizes()
SIZE = OUTPUT_SIZE

# Pre-calculate paths
NUM_EMITTERS = 12
TRAIL_LENGTH = 100
emitters_history = [[] for _ in range(NUM_EMITTERS)]

def setup():
    py5.size(*SIZE, py5.P3D)
    py5.pixel_density(1)
    py5.color_mode(py5.HSB, 360, 100, 100, 100)
    FRAMES_DIR.mkdir(exist_ok=True)
    py5.background(0)
    py5.blend_mode(py5.BLEND)  # or the next frame adds this whole picture to itself, until all is white

def draw():
    if py5.frame_count <= 2:
        py5.background(0)  # P2D and P3D start with two gray pictures: clear both
    py5.blend_mode(py5.BLEND)
    py5.no_stroke()
    py5.fill(0, 15)
    py5.hint(py5.DISABLE_DEPTH_TEST)  # the picture is light on light, and depth from earlier frames would hide new lines
    py5.rect(0, 0, py5.width, py5.height)
    
    py5.blend_mode(py5.ADD)
    
    t = py5.frame_count * 0.03
    
    py5.translate(py5.width/2, py5.height/2, 0)
    py5.rotate_x(t * 0.2)
    py5.rotate_y(t * 0.3)
    
    py5.no_fill()
    py5.stroke_weight(2)
    
    for i in range(NUM_EMITTERS):
        # Calculate complex Lissajous path
        a1 = 3 + i * 0.1
        a2 = 4 + i * 0.1
        a3 = 5 + i * 0.1
        
        x = py5.sin(t * a1 + i) * 600
        y = py5.sin(t * a2 + i * 2) * 600
        z = py5.sin(t * a3 + i * 3) * 600
        
        emitters_history[i].append((x, y, z))
        if len(emitters_history[i]) > TRAIL_LENGTH:
            emitters_history[i].pop(0)
            
        # Draw trail
        if len(emitters_history[i]) > 1:
            hue = (180 + i * 15 + t * 20) % 360
            
            py5.begin_shape(py5.LINE_STRIP)
            for j, pos in enumerate(emitters_history[i]):
                alpha = py5.remap(j, 0, TRAIL_LENGTH, 0, 100)
                py5.stroke(hue, 80, 90, alpha)
                py5.vertex(pos[0], pos[1], pos[2])
            py5.end_shape()
            
            # Draw glowing tip
            py5.push_matrix()
            py5.translate(x, y, z)
            py5.no_stroke()
            py5.fill(hue, 50, 100, 80)
            py5.sphere_detail(5)
            py5.sphere(8)
            py5.pop_matrix()

    if py5.frame_count % 60 == 0:
        py5.load_np_pixels()

    py5.blend_mode(py5.BLEND)  # or the next frame adds this whole picture to itself, until all is white
    py5.save_frame(str(FRAMES_DIR / "frame-####.png"))

    if py5.frame_count % 60 == 0:
        print(f"[Render Progress] Frame {py5.frame_count}/{TOTAL_FRAMES} ({(py5.frame_count/TOTAL_FRAMES)*100:.1f}%)")
        sys.stdout.flush()

    if py5.frame_count >= TOTAL_FRAMES:
        py5.exit_sketch()
        
        subprocess.run([
            "ffmpeg", "-y", "-r", str(FPS),
            "-i", str(FRAMES_DIR / "frame-%04d.png"),
            "-vcodec", "libx264", "-pix_fmt", "yuv420p",
            str(SKETCH_DIR / f"{WORK_NAME}.mp4"),
        ], check=True)
        
        mid = str(FRAMES_DIR / f"frame-{TOTAL_FRAMES // 2:04d}.png")
        subprocess.run(["cp", mid, str(SKETCH_DIR / PREVIEW_FILENAME)], check=True)
        
        if FRAMES_DIR.exists():
            shutil.rmtree(FRAMES_DIR)
            
        import os
        os._exit(0)

py5.run_sketch()
