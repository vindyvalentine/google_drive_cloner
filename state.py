import os
import json
import time
import re
import config
import hashlib
from typing import Any, Optional, Dict
from models import State, Snap, MapType

def load_state(path: str) -> Optional[State]:
    if not path:
        return None
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
            if isinstance(data, dict) and "tasks" in data:
                from models import Task
                return State(tasks=[Task(**t) for t in data["tasks"]])
            return None
    return None

def save_state(path: str, state: State) -> None:
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"tasks": [t.__dict__ for t in state.tasks]}, f)

def load_snapshot(path: str) -> Optional[Snap]:
    if not path:
        return None
    if os.path.exists(path):
        with open(path) as f:
            snap = json.load(f)
            files = snap["files"]
            tree: MapType = {}
            from models import MapEntry
            for item in files:
                key = (item["path"], item["checksum"], item["path_id"])
                tree[key] = MapEntry(
                    id=item["id"],
                    path=item.get("path"),
                    path_id=item.get("path_id"),
                    md5Checksum=item.get("md5Checksum"),
                    mimeType=item["mimeType"],
                    name=item.get("name"),
                    md5Folder=item.get("md5Folder"),
                    checksum=item.get("checksum"),
                )
            return Snap(snapshot_id=snap.get("snapshot_id"), files=tree, generated=snap.get("generated"))
    return None


def _sanitize_id(folder_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", folder_id)


def state_path_for_snapshots(src_snapshot_id: str, dst_snapshot_id: str) -> str:
    """Return a state path unique to the pair of snapshot ids.

    This makes the state invalid when either snapshot changes.
    """
    combined = f"{src_snapshot_id}::{dst_snapshot_id}"
    hid = hashlib.md5(combined.encode("utf-8")).hexdigest()
    fname = f"state_{hid}.json"
    return os.path.join(config.STATE_DIR, fname)


def load_snapshot_for(folder_id: str) -> Optional[Snap]:
    return load_snapshot(_latest_snapshot_path(folder_id))


def save_snapshot_for(folder_id: str, tree: MapType) -> Snap:
    snap_dict = {
        "generated": time.time(),
        "files": [
            {
                "path": p[0],
                "path_id": p[2],
                "checksum": f.md5Folder or f.md5Checksum or p[1],
                "id": f.id,
                "md5Checksum": getattr(f, "md5Checksum", None),
                "mimeType": f.mimeType,
                "name": f.name,
                "md5Folder": f.md5Folder,
            } for p, f in tree.items()
        ]
    }
    files_json = json.dumps(snap_dict["files"], sort_keys=True, ensure_ascii=False).encode("utf-8")
    snap_id = hashlib.md5(files_json).hexdigest()
    snap_dict["snapshot_id"] = snap_id
    if not os.path.exists(config.SNAPSHOT_DIR):
        os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
    ts = int(time.time())
    safe_id = _sanitize_id(folder_id)
    fname = f"snapshot_{safe_id}_{ts}_{snap_id}.json"
    path = os.path.join(config.SNAPSHOT_DIR, fname)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snap_dict, f, ensure_ascii=False)
    return Snap(snapshot_id=snap_id, files=tree, generated=snap_dict["generated"])


def _latest_snapshot_path(folder_id: str) -> Optional[str]:
    safe_id = _sanitize_id(folder_id)
    if not os.path.exists(config.SNAPSHOT_DIR):
        return None
    best = None
    best_ts = -1
    for fn in os.listdir(config.SNAPSHOT_DIR):
        if not fn.startswith("snapshot_"):
            continue

        rest = fn[len("snapshot_"):]
        try:
            safe_part, ts_part, snapid_part = rest.rsplit("_", 2)
        except ValueError:
            continue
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

