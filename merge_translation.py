"""
Override root_pos/root_rot from old pkl onto new pkl's dof_pos.
Old has correct translation, new has correct joint poses.
Old has 2 extra frames at start (the unstable GVHMR frames we now trim).
"""
import pickle
import numpy as np
import os

CLIPS = ["lefthand", "leftjump", "leftstep", "righthand", "rightjump", "rightstep"]
ROBOT = "booster_t1"
OLD_DIR = "outputs/oldpipe"
NEW_DIR = "outputs"

for name in CLIPS:
    old_path = os.path.join(OLD_DIR, f"{name}_{ROBOT}.pkl")
    new_path = os.path.join(NEW_DIR, f"{name}_{ROBOT}.pkl")

    with open(old_path, "rb") as f:
        old = pickle.load(f)
    with open(new_path, "rb") as f:
        new = pickle.load(f)

    n_old = len(old["root_pos"])
    n_new = len(new["dof_pos"])
    offset = n_old - n_new  # should be 2

    if offset < 0:
        print(f"[SKIP] {name}: new ({n_new}) longer than old ({n_old}), can't align")
        continue

    merged = {
        "fps":           new["fps"],
        "root_pos":      old["root_pos"][offset:],
        "root_rot":      old["root_rot"][offset:],
        "dof_pos":       new["dof_pos"],
        "local_body_pos": new.get("local_body_pos"),
        "link_body_list": new.get("link_body_list"),
    }

    assert len(merged["root_pos"]) == len(merged["dof_pos"]), \
        f"{name}: length mismatch after alignment ({len(merged['root_pos'])} vs {len(merged['dof_pos'])})"

    with open(new_path, "wb") as f:
        pickle.dump(merged, f)

    print(f"[OK] {name}: merged {n_old} old + {n_new} new -> {len(merged['dof_pos'])} frames (offset={offset})")
