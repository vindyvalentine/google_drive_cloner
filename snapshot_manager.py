import os
import config
from state import load_snapshot_for, save_snapshot_for, load_state, save_state, state_path_for_snapshots

def ensure_dirs():
    for d in (config.SNAPSHOT_DIR, config.STATE_DIR):
        if d and not os.path.exists(d):
            os.makedirs(d, exist_ok=True)

def get_snapshots(drive, src_root, dst_root):
    src_snap = load_snapshot_for(src_root)
    dst_snap = load_snapshot_for(dst_root)
    return src_snap, dst_snap

def handle_snapshot(drive, folder_id, label, snap, map_tree_func):
    import time
    def format_age(seconds):
        seconds = int(seconds)
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h > 0:
            return f"{h}h {m}m {s}s"
        elif m > 0:
            return f"{m}m {s}s"
        else:
            return f"{s}s"
    if snap:
        gen = snap.get("generated")
        age = int(time.time() - gen) if gen else None
        age_msg = f" (age: {format_age(age)})" if age is not None else ""
        use = input(f"Cached {label} snapshot found{age_msg}. Use this snapshot? (yes/no): ").strip().lower()
        if use == "yes":
            print(f"⚡ Using cached {label} snapshot")
            folder_map = snap["files"]
        else:
            print(f"🔍 Rescanning {label}...")
            folder_map = map_tree_func(drive, folder_id, label)
            snap = save_snapshot_for(folder_id, folder_map)
    else:
        print(f"🔍 No {label} snapshot found — scanning")
        folder_map = map_tree_func(drive, folder_id, label)
        snap = save_snapshot_for(folder_id, folder_map)
    return snap, folder_map

def get_state(src_snap, dst_snap):
    state_path = state_path_for_snapshots(src_snap["snapshot_id"], dst_snap["snapshot_id"])
    state = load_state(state_path)
    return state, state_path
