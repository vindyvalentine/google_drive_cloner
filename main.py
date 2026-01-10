from auth import get_drive
import config
import os
from validate import validate_folder
from scanner import map_tree
from diff import diff
from state import *
from folder import FolderManager
from executor import execute_copy, execute_delete

drive = get_drive()
print("✅ Drive API ready")

for d in (config.SNAPSHOT_DIR, config.STATE_DIR):
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)

def _prompt_with_default(prompt, default=None):
    if default:
        val = input(f"{prompt} [{default}]: ").strip()
        return val if val else default
    return input(f"{prompt}: ").strip()


SRC_ROOT = _prompt_with_default("SRC Folder ID", getattr(config, "SRC_ROOT", None))
DST_ROOT = _prompt_with_default("DST Folder ID", getattr(config, "DST_ROOT", None))


if input("MODE MIRROR EXACT (rsync-style). Continue? (yes/no): ").lower() != "yes":
    exit("❌ Cancelled")

validate_folder(drive, SRC_ROOT, "SRC")
validate_folder(drive, DST_ROOT, "DST")

src_snap = load_snapshot_for(SRC_ROOT)
dst_snap = load_snapshot_for(DST_ROOT)

import time

if src_snap:
    gen = src_snap.get("generated")
    age = int(time.time() - gen) if gen else None
    age_msg = f" (age: {age}s)" if age is not None else ""
    use = input(f"Cached SRC snapshot found{age_msg}. Use this snapshot? (yes/no): ").strip().lower()
    if use == "yes":
        print("⚡ Using cached SRC snapshot")
        src_map = {
            p: {
                "id": v["id"],
                "md5Checksum": v["md5"],
                "mimeType": v["mime"],
                "name": v.get("name"),
            } for p, v in src_snap["files"].items()
        }
    else:
        print("🔍 Rescanning SRC...")
        src_map = map_tree(drive, SRC_ROOT, "SRC")
        src_snap = save_snapshot_for(SRC_ROOT, src_map)
else:
    print("🔍 No SRC snapshot found — scanning")
    src_map = map_tree(drive, SRC_ROOT, "SRC")
    src_snap = save_snapshot_for(SRC_ROOT, src_map)

if dst_snap:
    gen = dst_snap.get("generated")
    age = int(time.time() - gen) if gen else None
    age_msg = f" (age: {age}s)" if age is not None else ""
    use = input(f"Cached DST snapshot found{age_msg}. Use this snapshot? (yes/no): ").strip().lower()
    if use == "yes":
        print("⚡ Using cached DST snapshot")
        dst_map = {
            p: {
                "id": v["id"],
                "md5Checksum": v["md5"],
                "mimeType": v["mime"]
            } for p, v in dst_snap["files"].items()
        }
    else:
        print("🔍 Rescanning DST...")
        dst_map = map_tree(drive, DST_ROOT, "DST")
        dst_snap = save_snapshot_for(DST_ROOT, dst_map)
else:
    print("🔍 No DST snapshot found — scanning")
    dst_map = map_tree(drive, DST_ROOT, "DST")
    dst_snap = save_snapshot_for(DST_ROOT, dst_map)

state_path = state_path_for_snapshots(src_snap["snapshot_id"], dst_snap["snapshot_id"])
state = load_state(state_path)

copy_list, delete_list = diff(src_map, dst_map)


print(f"\n📄 COPY  : {len(copy_list)}")
print(f"🗑 DELETE: {len(delete_list)}")

if len(delete_list) > config.MAX_DELETE:
    exit("❌ Delete exceeds safe limit")

config.DRY_RUN = True
print("\n--- DRY RUN (no actual changes will be made) ---")
folder_mgr = FolderManager(drive, DST_ROOT)

execute_copy(
    drive,
    copy_list,
    state,
    lambda s: save_state(state_path, s),
    folder_mgr
)

execute_delete(drive, delete_list, state, lambda s: save_state(state_path, s))

ans = input("\nApply real changes now? (yes/no): ").strip().lower()
if ans == "yes":
    config.DRY_RUN = False
    # recreate manager to avoid cached DRY_ ids
    folder_mgr = FolderManager(drive, DST_ROOT)

    execute_copy(
        drive,
        copy_list,
        state,
        lambda s: save_state(state_path, s),
        folder_mgr
    )

    execute_delete(drive, delete_list, state, lambda s: save_state(state_path, s))

    print("✅ MIRROR COMPLETE")
else:
    print("❌ Eksekusi nyata dibatalkan. Hanya dry-run yang dijalankan.")
