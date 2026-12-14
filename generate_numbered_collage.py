"""
Render robot motion videos for the numbered dataset (1-1 through 8-1)
and assemble a 4x2 grid collage, saved to zzzzqueuevideos/.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import mujoco as mj
import imageio
import subprocess
from general_motion_retargeting import load_robot_motion, ROBOT_XML_DICT, ROBOT_BASE_DICT, VIEWER_CAM_DISTANCE_DICT

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUTS_DIR = os.path.join(SCRIPT_DIR, "outputs")
VIDEOS_DIR = os.path.join(SCRIPT_DIR, "videos")
QUEUE_DIR = os.path.join(SCRIPT_DIR, "..", "..", "zzzzqueuevideos")
ROBOT = "booster_t1"
VIDEO_W, VIDEO_H = 640, 480

NAMES = [f"{n}-1" for n in range(1, 9)]
COLS, ROWS = 4, 2

os.makedirs(VIDEOS_DIR, exist_ok=True)

robot_base = ROBOT_BASE_DICT[ROBOT]
cam_distance = VIEWER_CAM_DISTANCE_DICT[ROBOT]
xml_path = str(ROBOT_XML_DICT[ROBOT])

rendered_paths = []

for name in NAMES:
    pkl_path = os.path.join(OUTPUTS_DIR, f"{name}_{ROBOT}.pkl")
    video_path = os.path.join(VIDEOS_DIR, f"{name}_{ROBOT}.mp4")
    rendered_paths.append((name, video_path))

    if not os.path.exists(pkl_path):
        print(f"[SKIP] {pkl_path} not found")
        continue

    print(f"Rendering {name} ...", end=" ", flush=True)

    (_, motion_fps, motion_root_pos, motion_root_rot,
     motion_dof_pos, _, _) = load_robot_motion(pkl_path)

    model = mj.MjModel.from_xml_path(xml_path)
    data = mj.MjData(model)
    mj.mj_step(model, data)

    cam = mj.MjvCamera()
    cam.distance = cam_distance
    cam.elevation = -10
    cam.azimuth = 270

    opt = mj.MjvOption()
    scene = mj.MjvScene(model, maxgeom=1000)

    with mj.Renderer(model, height=VIDEO_H, width=VIDEO_W) as renderer:
        with imageio.get_writer(video_path, fps=int(motion_fps)) as writer:
            for frame_idx in range(len(motion_root_pos)):
                data.qpos[:3] = motion_root_pos[frame_idx]
                data.qpos[3:7] = motion_root_rot[frame_idx]
                data.qpos[7:] = motion_dof_pos[frame_idx]
                mj.mj_forward(model, data)
                cam.lookat = data.xpos[model.body(robot_base).id].copy()
                renderer.update_scene(data, camera=cam, scene_option=opt)
                img = renderer.render()
                writer.append_data(img)

    print(f"saved -> {video_path}")

print("\nBuilding collage...")

available = [(name, path) for name, path in rendered_paths if os.path.exists(path)]
n = len(available)
if n == 0:
    print("No rendered videos found, aborting.")
    sys.exit(1)

# Pad to COLS*ROWS if needed using a black frame video
while len(available) < COLS * ROWS:
    available.append(available[-1])

tile_w = VIDEO_W // 2
tile_h = VIDEO_H // 2

# Build ffmpeg xstack filter
inputs = []
filter_parts = []
for i, (name, path) in enumerate(available[: COLS * ROWS]):
    inputs += ["-i", path]
    col = i % COLS
    row = i // COLS
    x = col * tile_w
    y = row * tile_h
    filter_parts.append(f"[{i}:v]scale={tile_w}:{tile_h}[v{i}]")

layout = "|".join(
    f"{(i % COLS) * tile_w}_{(i // COLS) * tile_h}"
    for i in range(COLS * ROWS)
)
stream_refs = "".join(f"[v{i}]" for i in range(COLS * ROWS))
filter_complex = (
    ";".join(filter_parts)
    + f";{stream_refs}xstack=inputs={COLS * ROWS}:layout={layout}[out]"
)

collage_path = os.path.join(QUEUE_DIR, f"numbered_robot_collage_{COLS}x{ROWS}.mp4")

cmd = (
    ["ffmpeg", "-y"]
    + inputs
    + [
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "fast",
        collage_path,
    ]
)

print("Running ffmpeg...")
subprocess.run(cmd, check=True)
print(f"\nCollage saved -> {collage_path}")
