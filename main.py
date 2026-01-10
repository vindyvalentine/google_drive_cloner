#!/usr/bin/env python3
import os
import json
import time
import random
import threading
from tqdm import tqdm
from googleapiclient.errors import HttpError

from auth import get_drive

# ================= CONFIG =================
DRY_RUN = False
MAX_DELETE = 500
RETRY_MAX = 6

STATE_FILE = "sync_state.json"
SRC_SNAPSHOT = "src_snapshot.json"
DST_SNAPSHOT = "dst_snapshot.json"

# =========================================
drive = get_drive()
state_lock = threading.Lock()
folder_lock = threading.Lock()
folder_cache = {}

print("✅ Drive API ready")

# ================= INPUT ==================
SRC_ROOT = input("SRC Folder ID: ").strip()
DST_ROOT = input("DST Folder ID: ").strip()

confirm = input("MODE MIRROR EXACT (rsync-style). Lanjut? (yes/no): ")
if confirm.lower() != "yes":
    exit("❌ Dibatalkan")

# ================= STATE ==================
if os.path.exists(STATE_FILE):
    with open(STATE_FILE) as f:
        state = json.load(f)
else:
    state = {}

# ================= UTILS ==================
def retry(fn):
    for i in range(RETRY_MAX):
        try:
            return fn()
        except HttpError as e:
            if e.resp.status in (403, 429, 500, 503):
                time.sleep((2 ** i) + random.random())
            else:
                raise
    raise RuntimeError("Retry failed")

# ================= VALIDATE ===============
def validate_folder(fid, label):
    meta = retry(lambda: drive.files().get(
        fileId=fid,
        fields="id,name,mimeType,trashed",
        supportsAllDrives=True
    ).execute())

    if meta.get("trashed"):
        exit(f"❌ {label} folder di-trash")

    if meta["mimeType"] != "application/vnd.google-apps.folder":
        exit(f"❌ {label} ID BUKAN folder")

    print(f"✅ {label} OK: {meta['name']}")

validate_folder(SRC_ROOT, "SRC")
validate_folder(DST_ROOT, "DST")

# ================= SNAPSHOT =================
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

# ================= LIST ====================
def list_files(folder_id):
    files = []
    token = None
    while True:
        r = retry(lambda: drive.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields="nextPageToken,files(id,name,mimeType,md5Checksum)",
            pageToken=token,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
            pageSize=1000
        ).execute())

        files.extend(r["files"])
        token = r.get("nextPageToken")
        if not token:
            break
    return files

# ================= SCAN TREE ===============
def map_tree(root_id, label):
    tree = {}
    stack = [(root_id, "")]
    scanned = 0

    while stack:
        fid, path = stack.pop()
        files = list_files(fid)
        scanned += 1

        if scanned % 10 == 0:
            print(f"  📁 {label} scanned folders: {scanned}, files: {len(tree)}")

        for f in files:
            full = f"{path}/{f['name']}"
            tree[full] = f
            if f["mimeType"] == "application/vnd.google-apps.folder":
                stack.append((f["id"], full))

    if not tree:
        exit(f"❌ {label} kosong / tidak bisa diakses")

    file_count = sum(
        1 for f in tree.values()
        if f["mimeType"] != "application/vnd.google-apps.folder"
    )

    print(
        f"  📁 {label} scanned folders: {scanned}, "
        f"files: {file_count}"
    )
    return tree

# ================= LOAD OR SCAN ============
src_snap = load_snapshot(SRC_SNAPSHOT)
dst_snap = load_snapshot(DST_SNAPSHOT)

if src_snap:
    print("⚡ Using cached SRC snapshot")
    src_map = {
        p: {
            "id": v["id"],
            "md5Checksum": v["md5"],
            "mimeType": v["mime"],
            "name": v["name"],
        } for p, v in src_snap["files"].items()
    }
else:
    print("🔍 Scanning SRC...")
    src_map = map_tree(SRC_ROOT, "SRC")
    save_snapshot(SRC_SNAPSHOT, src_map)

if dst_snap:
    print("⚡ Using cached DST snapshot")
    dst_map = {
        p: {
            "id": v["id"],
            "md5Checksum": v["md5"],
            "mimeType": v["mime"]
        } for p, v in dst_snap["files"].items()
    }
else:
    print("🔍 Scanning DST...")
    dst_map = map_tree(DST_ROOT, "DST")
    save_snapshot(DST_SNAPSHOT, dst_map)

# ================= DIFF ====================
def diff(src, dst):
    to_copy, to_delete = [], []

    for path, f in src.items():
        if f["mimeType"] != "application/vnd.google-apps.folder":
            d = dst.get(path)
            if not d or f.get("md5Checksum") != d.get("md5Checksum"):
                to_copy.append((f, path))

    for path, f in dst.items():
        if path not in src:
            to_delete.append(f)

    return to_copy, to_delete

copy_list, delete_list = diff(src_map, dst_map)

print(f"\n📄 COPY  : {len(copy_list)}")
print(f"🗑 DELETE: {len(delete_list)}")

if len(delete_list) > MAX_DELETE:
    exit("❌ Delete melebihi batas aman")

print(f"\n🚀 MODE: {'DRY-RUN' if DRY_RUN else 'EXECUTE'}")

# ================= FOLDER CACHE ============
def ensure_folder(path):
    parts = path.strip("/").split("/")[:-1]
    parent = DST_ROOT
    cur = ""

    for p in parts:
        cur += "/" + p
        if cur in folder_cache:
            parent = folder_cache[cur]
            continue

        r = retry(lambda: drive.files().list(
            q=f"name='{p}' and mimeType='application/vnd.google-apps.folder' and '{parent}' in parents",
            fields="files(id)",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
            pageSize=1
        ).execute())

        if r["files"]:
            fid = r["files"][0]["id"]
        else:
            if DRY_RUN:
                print(f"[DRY] CREATE FOLDER {cur}")
                fid = f"DRY_{cur}"
            else:
                fid = retry(lambda: drive.files().create(
                    body={
                        "name": p,
                        "mimeType": "application/vnd.google-apps.folder",
                        "parents": [parent]
                    },
                    fields="id",
                    supportsAllDrives=True
                ).execute())["id"]

        folder_cache[cur] = fid
        parent = fid

    return parent

# ================= EXECUTE =================
for src, path in tqdm(copy_list, desc="COPY"):
    checksum = src.get("md5Checksum")
    if state.get(path) == checksum:
        continue

    parent = ensure_folder(path)

    if DRY_RUN:
        print(f"[DRY] COPY {path}")
        continue

    retry(lambda: drive.files().copy(
        fileId=src["id"],
        body={"name": src["name"], "parents": [parent]},
        supportsAllDrives=True
    ).execute())

    state[path] = checksum
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

for f in tqdm(delete_list, desc="DELETE"):
    if DRY_RUN:
        print(f"[DRY] DELETE {f['name']}")
        continue

    retry(lambda: drive.files().delete(
        fileId=f["id"],
        supportsAllDrives=True
    ).execute())

print("✅ MIRROR COMPLETE")
