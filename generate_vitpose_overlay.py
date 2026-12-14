#!/usr/bin/env python3
"""Generate VitPose skeleton overlay on video."""

import torch
import cv2
from pathlib import Path
from tqdm import tqdm
import sys
sys.path.insert(0, 'GVHMR')

from hmr4d.utils.video_io_utils import get_video_lwh, get_video_reader, get_writer
from hmr4d.utils.vis.cv2_utils import draw_coco17_skeleton_batch

def generate_vitpose_overlay(video_name="WhatsApp Video 2026-04-18 at 12.21.08", output_dir="GVHMR/outputs/demo"):
    """Generate VitPose skeleton overlay video."""

    output_path = Path(output_dir) / video_name

    # Load cached VitPose keypoints
    vitpose_file = output_path / "preprocess" / "vitpose.pt"
    if not vitpose_file.exists():
        print(f"❌ VitPose cache not found: {vitpose_file}")
        return False

    vitpose = torch.load(vitpose_file)
    print(f"✓ Loaded VitPose keypoints: {vitpose.shape}")  # (L, 17, 3)

    # Load video
    video_file = output_path / "0_input_video.mp4"
    if not video_file.exists():
        print(f"❌ Video not found: {video_file}")
        return False

    video = []
    reader = get_video_reader(str(video_file))
    for frame in reader:
        video.append(frame)
    reader.close()

    print(f"✓ Loaded video: {len(video)} frames")

    # Draw skeleton overlays
    print("✓ Drawing skeleton overlays...")
    video_overlay = draw_coco17_skeleton_batch(video, vitpose, conf_thr=0.5)

    # Save overlay video
    overlay_output = output_path / "vitpose_skeleton_overlay.mp4"
    fps = 30
    h, w = video_overlay[0].shape[:2]

    print(f"✓ Writing overlay video to {overlay_output}")
    writer = get_writer(str(overlay_output), fps=fps, crf=23)
    for frame in tqdm(video_overlay, desc="Writing overlay"):
        writer.write_frame(frame)
    writer.close()

    print(f"\n✅ Skeleton overlay saved: {overlay_output}")
    return True

if __name__ == "__main__":
    success = generate_vitpose_overlay()
    sys.exit(0 if success else 1)
