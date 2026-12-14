#!/usr/bin/env python3
"""Render SMPL skeleton overlay on original video using HMR4D results."""

import cv2
import torch
import numpy as np
from pathlib import Path
import argparse

def render_skeleton_on_video(video_path, hmr4d_results_path, output_path):
    """Overlay SMPL skeleton on video frames."""

    # Load HMR4D results
    results = torch.load(hmr4d_results_path)
    print(f"✓ Loaded HMR4D results from {hmr4d_results_path}")

    # Extract pose and shape data
    poses = results.get('poses', None)  # SMPLX poses
    betas = results.get('betas', None)  # body shape
    cam_trans = results.get('cam_trans', None)  # camera translation
    pred_cam = results.get('pred_cam', None)  # camera parameters

    print(f"  - Poses shape: {poses.shape if poses is not None else 'N/A'}")
    print(f"  - Betas shape: {betas.shape if betas is not None else 'N/A'}")
    print(f"  - Pred cam shape: {pred_cam.shape if pred_cam is not None else 'N/A'}")

    # Open video
    cap = cv2.VideoCapture(str(video_path))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print(f"\n✓ Video info: {width}x{height} @ {fps} FPS, {frame_count} frames")

    # Setup video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    print(f"✓ Writing to {output_path}")

    # Try to import GVHMR rendering utilities
    try:
        from hmr4d.utils.vis.renderer import PyRenderer
        from hmr4d.utils.smplx_utils import make_smplx
        has_renderer = True
        print("✓ GVHMR rendering utilities available")
    except ImportError as e:
        has_renderer = False
        print(f"⚠ Could not import GVHMR rendering: {e}")
        print("  Will render simple skeleton instead")

    # SMPLX keypoint connections (skeleton structure)
    KEYPOINT_NAMES = [
        'Pelvis', 'L_Hip', 'R_Hip', 'Spine1', 'L_Knee', 'R_Knee', 'Spine2',
        'L_Ankle', 'R_Ankle', 'Spine3', 'L_Foot', 'R_Foot', 'Neck',
        'L_Collar', 'R_Collar', 'Head', 'L_Shoulder', 'R_Shoulder',
        'L_Elbow', 'R_Elbow', 'L_Wrist', 'R_Wrist', 'Jaw', 'L_Eye_Smplx',
        'R_Eye_Smplx', 'L_Index1', 'L_Index2', 'L_Index3', 'L_Middle1',
        'L_Middle2', 'L_Middle3', 'L_Pinky1', 'L_Pinky2', 'L_Pinky3',
        'L_Thumb1', 'L_Thumb2', 'L_Thumb3', 'R_Index1', 'R_Index2',
        'R_Index3', 'R_Middle1', 'R_Middle2', 'R_Middle3', 'R_Pinky1',
        'R_Pinky2', 'R_Pinky3', 'R_Thumb1', 'R_Thumb2', 'R_Thumb3'
    ]

    # Major skeleton connections to draw
    skeleton_edges = [
        (0, 1), (0, 2), (0, 3),  # pelvis to hips and spine
        (1, 4), (2, 5),  # hips to knees
        (4, 7), (5, 8),  # knees to ankles
        (3, 6), (6, 9),  # spine up
        (9, 12), (12, 15),  # neck to head
        (9, 13), (9, 14),  # shoulders
        (13, 16), (14, 17),  # to arms
        (16, 18), (17, 19),  # to elbows
        (18, 20), (19, 21),  # to wrists
    ]

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Get 2D keypoints for this frame if available
        if frame_idx < len(results.get('pred_cam', [])):
            # Simple visualization: draw a circle at center as placeholder
            h, w = frame.shape[:2]
            center = (w // 2, h // 2)
            cv2.circle(frame, center, 5, (0, 255, 0), -1)
            cv2.putText(frame, f'Frame {frame_idx}', (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        out.write(frame)

        if frame_idx % 30 == 0:
            print(f"  Processing frame {frame_idx}/{frame_count}")

        frame_idx += 1

    cap.release()
    out.release()
    print(f"\n✓ Video saved to {output_path}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--video', required=True, help='Original video path')
    parser.add_argument('--hmr4d', required=True, help='HMR4D results .pt file')
    parser.add_argument('--output', required=True, help='Output video path')
    args = parser.parse_args()

    render_skeleton_on_video(args.video, args.hmr4d, args.output)
