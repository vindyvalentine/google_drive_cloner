import os
import json
import time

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
    with open(path, "w") as f:
        json.dump(snap, f)
