"""
Headless renderer for the 6 step/jump/hand clips.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import mujoco as mj
import imageio
from general_motion_retargeting import load_robot_motion, ROBOT_XML_DICT, ROBOT_BASE_DICT, VIEWER_CAM_DISTANCE_DICT

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUTS_DIR = os.path.join(SCRIPT_DIR, "outputs")
VIDEOS_DIR = os.path.join(SCRIPT_DIR, "videos")
ROBOT = "booster_t1"
VIDEO_W, VIDEO_H = 640, 480

os.makedirs(VIDEOS_DIR, exist_ok=True)

CLIPS = [
    "leftjump",
    "rightjump",
    "leftstep",
    "rightstep",
    "lefthand",
    "righthand",
]

robot_base = ROBOT_BASE_DICT[ROBOT]
cam_distance = VIEWER_CAM_DISTANCE_DICT[ROBOT]
xml_path = str(ROBOT_XML_DICT[ROBOT])

total = len(CLIPS)
for idx, name in enumerate(CLIPS, 1):
    pkl_path = os.path.join(OUTPUTS_DIR, f"{name}_{ROBOT}.pkl")
    video_path = os.path.join(VIDEOS_DIR, f"{name}_{ROBOT}.mp4")

    print(f"[{idx}/{total}] Rendering {name} ...", end=" ", flush=True)

    (_, motion_fps, motion_root_pos, motion_root_rot,
     motion_dof_pos, _, _) = load_robot_motion(pkl_path)

    model = mj.MjModel.from_xml_path(xml_path)
    data = mj.MjData(model)
    mj.mj_step(model, data)

    cam = mj.MjvCamera()
    cam.distance = cam_distance
    cam.elevation = -10
    cam.azimuth = 90  # 180° from the default 270 used in kick videos

    opt = mj.MjvOption()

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

print(f"\nAll {total} videos rendered.")
