"""Render SMPL body from front view overlaid onto a background video."""
import torch
import numpy as np
import argparse
from pathlib import Path
from tqdm import tqdm

from hmr4d.utils.smplx_utils import make_smplx
from hmr4d.utils.net_utils import to_cuda
from hmr4d.utils.vis.renderer import Renderer, get_global_cameras_static
from hmr4d.utils.video_io_utils import get_video_lwh, get_writer, get_video_reader
from hmr4d.utils.geo_transform import apply_T_on_points, compute_T_ayfz2ay
from hmr4d.utils.geo.hmr_cam import create_camera_sensor
from einops import einsum

CRF = 23


def render_front_overlay(results_pt: Path, video_path: Path, output_path: Path):
    pred = torch.load(results_pt)
    smplx = make_smplx("supermotion").cuda()
    smplx2smpl = torch.load("hmr4d/utils/body_model/smplx2smpl_sparse.pt").cuda()
    faces_smpl = make_smplx("smpl").faces
    J_regressor = torch.load("hmr4d/utils/body_model/smpl_neutral_J_regressor.pt").cuda()

    smplx_out = smplx(**to_cuda(pred["smpl_params_global"]))
    pred_ay_verts = torch.stack([torch.matmul(smplx2smpl, v_) for v_ in smplx_out.vertices])

    def move_to_start_point_face_z(verts):
        verts = verts.clone()
        offset = einsum(J_regressor, verts[0], "j v, v i -> j i")[0]
        offset[1] = verts[:, :, [1]].min()
        verts = verts - offset
        T_ay2ayfz = compute_T_ayfz2ay(einsum(J_regressor, verts[[0]], "j v, l v i -> l j i"), inverse=True)
        verts = apply_T_on_points(verts, T_ay2ayfz)
        return verts

    verts_glob = move_to_start_point_face_z(pred_ay_verts)  # (L, V, 3) world space, face +Z

    # Front-view camera: vec_rot=0 places camera along +Z axis
    global_R, global_T, _ = get_global_cameras_static(
        verts_glob.cpu(),
        beta=2.0,
        cam_height_degree=10,
        target_center_height=1.0,
        vec_rot=0,
    )

    length, width, height = get_video_lwh(video_path)
    _, _, K = create_camera_sensor(width, height, 24)

    renderer = Renderer(width, height, device="cuda", faces=faces_smpl, K=K)
    reader = get_video_reader(video_path)

    writer = get_writer(output_path, fps=30, crf=CRF)
    for i, img_raw in tqdm(enumerate(reader), total=length, desc="Rendering Front Overlay"):
        R = global_R[i].cuda()  # (3, 3)
        T = global_T[i].cuda()  # (3,)
        v_world = verts_glob[i].cuda()  # (V, 3)

        # PyTorch3D convention: p_cam = p_world @ R + T  (row-vector)
        v_cam = v_world @ R + T

        img = renderer.render_mesh(v_cam, img_raw, [0.8, 0.8, 0.8])
        writer.write_frame(img)
    writer.close()
    reader.close()
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=str, required=True)
    parser.add_argument("--video", type=str, required=True)
    parser.add_argument("--output", type=str, required=True)
    args = parser.parse_args()

    render_front_overlay(Path(args.results), Path(args.video), Path(args.output))
