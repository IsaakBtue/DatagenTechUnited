"""Render SMPL mesh overlay on a background video using incam parameters."""
import torch
import argparse
from pathlib import Path
from tqdm import tqdm

from hmr4d.utils.smplx_utils import make_smplx
from hmr4d.utils.net_utils import to_cuda
from hmr4d.utils.vis.renderer import Renderer
from hmr4d.utils.video_io_utils import get_video_lwh, get_writer, get_video_reader

CRF = 23


def render_incam_overlay(results_pt: Path, video_path: Path, output_path: Path):
    pred = torch.load(results_pt)
    smplx = make_smplx("supermotion").cuda()
    smplx2smpl = torch.load("hmr4d/utils/body_model/smplx2smpl_sparse.pt").cuda()
    faces_smpl = make_smplx("smpl").faces

    smplx_out = smplx(**to_cuda(pred["smpl_params_incam"]))
    pred_c_verts = torch.stack([torch.matmul(smplx2smpl, v_) for v_ in smplx_out.vertices])

    length, width, height = get_video_lwh(video_path)
    K = pred["K_fullimg"][0]

    renderer = Renderer(width, height, device="cuda", faces=faces_smpl, K=K)
    reader = get_video_reader(video_path)

    writer = get_writer(output_path, fps=30, crf=CRF)
    for i, img_raw in tqdm(enumerate(reader), total=length, desc="Rendering Incam Overlay"):
        img = renderer.render_mesh(pred_c_verts[i].cuda(), img_raw, [0.8, 0.8, 0.8])
        writer.write_frame(img)
    writer.close()
    reader.close()
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=str, required=True, help="Path to hmr4d_results.pt")
    parser.add_argument("--video", type=str, required=True, help="Background video path")
    parser.add_argument("--output", type=str, required=True, help="Output video path")
    args = parser.parse_args()

    render_incam_overlay(Path(args.results), Path(args.video), Path(args.output))
