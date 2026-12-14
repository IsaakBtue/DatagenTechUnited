"""
Render videos for all .pkl robot motion files in a folder.

Usage:
    python generate_videos_folder.py --dir outputs/pending_videos/
    python generate_videos_folder.py --dir outputs/pending_videos/ --azimuth 90 --robot booster_t1
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import glob
import argparse
import mujoco as mj
import imageio
from general_motion_retargeting import load_robot_motion, ROBOT_XML_DICT, ROBOT_BASE_DICT, VIEWER_CAM_DISTANCE_DICT

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

parser = argparse.ArgumentParser()
parser.add_argument("--dir", default="outputs/pending_videos/", help="Folder containing .pkl files")
parser.add_argument("--file", default=None, help="Single .pkl file to render (overrides --dir)")
parser.add_argument("--robot", default="booster_t1")
parser.add_argument("--azimuth", type=float, default=90)
parser.add_argument("--elevation", type=float, default=-10)
parser.add_argument("--width", type=int, default=640)
parser.add_argument("--height", type=int, default=480)
parser.add_argument("--out-dir", default="videos/", help="Output directory for rendered videos")
parser.add_argument("--z-offset", type=float, default=0.0, help="Vertical offset in metres added to root position")
args = parser.parse_args()

out_dir = args.out_dir if os.path.isabs(args.out_dir) else os.path.join(SCRIPT_DIR, args.out_dir)
os.makedirs(out_dir, exist_ok=True)

if args.file:
    pkl_path_single = args.file if os.path.isabs(args.file) else os.path.join(SCRIPT_DIR, args.file)
    pkl_files = [pkl_path_single]
else:
    input_dir = args.dir if os.path.isabs(args.dir) else os.path.join(SCRIPT_DIR, args.dir)
    pkl_files = sorted(glob.glob(os.path.join(input_dir, f"*_{args.robot}.pkl")))
    if not pkl_files:
        # also try any pkl file if none match the robot suffix
        pkl_files = sorted(glob.glob(os.path.join(input_dir, "*.pkl")))

if not pkl_files:
    print(f"No .pkl files found in {input_dir}")
    sys.exit(0)

robot_base = ROBOT_BASE_DICT[args.robot]
cam_distance = VIEWER_CAM_DISTANCE_DICT[args.robot]
xml_path = str(ROBOT_XML_DICT[args.robot])

total = len(pkl_files)
src_label = args.file if args.file else input_dir
print(f"Found {total} pkl file(s) in {src_label}")

for idx, pkl_path in enumerate(pkl_files, 1):
    name = os.path.splitext(os.path.basename(pkl_path))[0]
    video_path = os.path.join(out_dir, f"{name}.mp4")

    print(f"[{idx}/{total}] Rendering {name} ...", end=" ", flush=True)

    (_, motion_fps, motion_root_pos, motion_root_rot,
     motion_dof_pos, _, _) = load_robot_motion(pkl_path)

    model = mj.MjModel.from_xml_path(xml_path)
    data = mj.MjData(model)
    mj.mj_step(model, data)

    cam = mj.MjvCamera()
    cam.distance = cam_distance
    cam.elevation = args.elevation
    cam.azimuth = args.azimuth

    opt = mj.MjvOption()

    with mj.Renderer(model, height=args.height, width=args.width) as renderer:
        with imageio.get_writer(video_path, fps=int(motion_fps)) as writer:
            for frame_idx in range(len(motion_root_pos)):
                pos = motion_root_pos[frame_idx].copy()
                pos[2] += args.z_offset
                data.qpos[:3] = pos
                data.qpos[3:7] = motion_root_rot[frame_idx]
                data.qpos[7:] = motion_dof_pos[frame_idx]
                mj.mj_forward(model, data)

                cam.lookat = data.xpos[model.body(robot_base).id].copy()

                renderer.update_scene(data, camera=cam, scene_option=opt)
                img = renderer.render()
                writer.append_data(img)

    print(f"saved -> {video_path}")

print(f"\nDone. {total} video(s) in {out_dir}")
