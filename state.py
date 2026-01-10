import os
import json
import time
import re
import config

def load_state(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {}

def save_state(path, state):
    with open(path, "w") as f:
        json.dump(state, f)

def load_snapshot(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None

def save_snapshot(path, tree):
    snap = {
        "generated": time.time(),
        "files": {
            p: {
                "id": f["id"],
                "md5": f.get("md5Checksum"),
                "mime": f["mimeType"],
                "name": f["name"],
            } for p, f in tree.items()
        }
    }
    # ensure snapshot dir exists
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)

    with open(path, "w") as f:
        json.dump(snap, f)


def _sanitize_id(folder_id: str) -> str:
    # keep only safe filename chars: alnum, dash, underscore
    return re.sub(r"[^A-Za-z0-9_-]", "_", folder_id)


def snapshot_path(folder_id: str, role: str) -> str:
    """Return a path for snapshot file for given folder id and role ('src'|'dst')."""
    fname = f"{role}_snapshot_{_sanitize_id(folder_id)}.json"
    return os.path.join(config.SNAPSHOT_DIR, fname)


def load_snapshot_for(folder_id: str, role: str):
    return load_snapshot(snapshot_path(folder_id, role))


def save_snapshot_for(folder_id: str, role: str, tree):
    return save_snapshot(snapshot_path(folder_id, role), tree)
