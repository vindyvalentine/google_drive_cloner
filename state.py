import os
import json
import time
import re
import config
import hashlib

def load_state(path):
    if not path:
        return {}
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {}

def save_state(path, state):
    # ensure directory exists for state file
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f)

def load_snapshot(path):
    if not path:
        return None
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


def state_path_for_snapshots(src_snapshot_id: str, dst_snapshot_id: str) -> str:
    """Return a state path unique to the pair of snapshot ids.

    This makes the state invalid when either snapshot changes.
    """
    combined = f"{src_snapshot_id}::{dst_snapshot_id}"
    hid = hashlib.md5(combined.encode("utf-8")).hexdigest()
    fname = f"state_{hid}.json"
    return os.path.join(config.STATE_DIR, fname)


def load_snapshot_for(folder_id: str):
    # load the latest snapshot file for this folder
    return load_snapshot(_latest_snapshot_path(folder_id))


def save_snapshot_for(folder_id: str, tree):
    # build snapshot dict
    snap = {
        "generated": time.time(),
        "files": {
            p: {
                "id": f["id"],
                "md5": f.get("md5Checksum"),
                "mime": f["mimeType"],
                "name": f.get("name"),
            } for p, f in tree.items()
        }
    }

    # compute snapshot id as md5 of canonical files JSON (content-based)
    files_json = json.dumps(snap["files"], sort_keys=True, ensure_ascii=False).encode("utf-8")
    snap_id = hashlib.md5(files_json).hexdigest()
    snap["snapshot_id"] = snap_id

    # ensure snapshot dir exists
    if not os.path.exists(config.SNAPSHOT_DIR):
        os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)

    # snapshot filename includes sanitized folder id and unix timestamp so we don't need pointer files
    ts = int(time.time())
    safe_id = _sanitize_id(folder_id)
    fname = f"snapshot_{safe_id}_{ts}_{snap_id}.json"
    path = os.path.join(config.SNAPSHOT_DIR, fname)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False)

    return snap


def _latest_snapshot_path(folder_id: str) -> str:
    # Find latest snapshot file by scanning snapshot filenames for this folder id.
    safe_id = _sanitize_id(folder_id)
    if not os.path.exists(config.SNAPSHOT_DIR):
        return None
    best = None
    best_ts = -1
    for fn in os.listdir(config.SNAPSHOT_DIR):
        # expected filename starts with: snapshot_
        if not fn.startswith("snapshot_"):
            continue

        # remove prefix and rsplit to allow underscores inside the sanitized folder id
        rest = fn[len("snapshot_"):]
        try:
            # rest -> <safe_id>_<ts>_<snapid>.json
            safe_part, ts_part, snapid_part = rest.rsplit("_", 2)
        except ValueError:
            # filename doesn't match expected pattern
            continue

        if safe_part != safe_id:
            continue

        try:
            ts_val = int(ts_part)
        except Exception:
            continue

        if ts_val > best_ts:
            best_ts = ts_val
            best = fn

    if best:
        return os.path.join(config.SNAPSHOT_DIR, best)
    return None

