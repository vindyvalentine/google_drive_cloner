
from auth import get_drive
import config
import os
import logging
from validate import validate_folder
from scanner import map_tree
from diff import diff
from state import *
from folder import FolderManager
from executor import execute_copy, execute_delete
from simulate_dryrun import simulate_copy, simulate_delete, recalc_folder_hashes
from copy import deepcopy
# Setup logging
logging.basicConfig(level=logging.WARNING, format='%(message)s')
logger = logging.getLogger(__name__)

# To enable debug output (IDs, checksums): uncomment below
# logging.getLogger().setLevel(logging.DEBUG)

drive = get_drive()
print("✅ Drive API ready")

for d in (config.SNAPSHOT_DIR, config.STATE_DIR):
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)

def _prompt_with_default(prompt, default=None):
    if default and default.strip():
        return default
    return input(f"{prompt}: ").strip()


SRC_ROOT = _prompt_with_default("SRC Folder ID", getattr(config, "SRC_ROOT", None))
DST_ROOT = _prompt_with_default("DST Folder ID", getattr(config, "DST_ROOT", None))

validate_folder(drive, SRC_ROOT, "SRC")
validate_folder(drive, DST_ROOT, "DST")

src_snap = load_snapshot_for(SRC_ROOT)
dst_snap = load_snapshot_for(DST_ROOT)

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

if src_snap:
    gen = src_snap.get("generated")
    age = int(time.time() - gen) if gen else None
    age_msg = f" (age: {format_age(age)})" if age is not None else ""
    use = input(f"Cached SRC snapshot found{age_msg}. Use this snapshot? (yes/no): ").strip().lower()
    if use == "yes":
        print("⚡ Using cached SRC snapshot")
        src_map = src_snap["files"]
    else:
        print("🔍 Rescanning SRC...")
        src_map = map_tree(drive, SRC_ROOT, "SRC")
        src_snap = save_snapshot_for(SRC_ROOT, src_map)
else:
    print("🔍 No SRC snapshot found — scanning")
    src_map = map_tree(drive, SRC_ROOT, "SRC")
    src_snap = save_snapshot_for(SRC_ROOT, src_map)

original_src_map = deepcopy(src_map)

if dst_snap:
    gen = dst_snap.get("generated")
    age = int(time.time() - gen) if gen else None
    age_msg = f" (age: {format_age(age)})" if age is not None else ""
    use = input(f"Cached DST snapshot found{age_msg}. Use this snapshot? (yes/no): ").strip().lower()
    if use == "yes":
        print("⚡ Using cached DST snapshot")
        dst_map = dst_snap["files"]
    else:
        print("🔍 Rescanning DST...")
        dst_map = map_tree(drive, DST_ROOT, "DST")
        dst_snap = save_snapshot_for(DST_ROOT, dst_map)
else:
    print("🔍 No DST snapshot found — scanning")
    dst_map = map_tree(drive, DST_ROOT, "DST")
    dst_snap = save_snapshot_for(DST_ROOT, dst_map)

original_dst_map = deepcopy(dst_map)

state_path = state_path_for_snapshots(src_snap["snapshot_id"], dst_snap["snapshot_id"])
state = load_state(state_path)


# Compute copy and delete tasks
copy_list, delete_list = diff(src_map, dst_map)

if len(delete_list) > config.MAX_DELETE:
    exit("❌ Delete exceeds safe limit")

# Initialize state with unified task structure if not already present
if not state or "tasks" not in state:
    state = {
        "tasks": [
            {
                "type": "copy",
                "id": f["id"],
                "path": path,
                "path_id": f.get("path_id"),
                "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                "mimeType": f.get("mimeType"),
                "name": f.get("name"),
                "executed": False
            } for f, path in copy_list
        ] + [
            {
                "type": "delete",
                "id": f["id"],
                "path": path,
                "path_id": f.get("path_id"),
                "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                "mimeType": f.get("mimeType"),
                "executed": False
            } for f, path in delete_list
        ]
    }
    save_state(state_path, state)


config.DRY_RUN = True
folder_mgr = FolderManager(drive, DST_ROOT)

# Split tasks for copy and delete
copy_tasks = [t for t in state["tasks"] if t["type"] == "copy"]
delete_tasks = [t for t in state["tasks"] if t["type"] == "delete"]

src_affected_roots = []
dst_affected_roots = []

# Collect affected paths for selective rescan
affected_paths = set()
for f, path in copy_list + delete_list:
    if f["mimeType"] != config.FOLDER_MIME:
        path = os.path.dirname(path)
    affected_paths.add(path)
    current = path
    while current:
        current = os.path.dirname(current)
        if current == "/":
            break
        if current:
            affected_paths.add(current)

for path in affected_paths:
    for key, f in src_map.items():
        if f.get("path") == path and f.get("mimeType") == config.FOLDER_MIME:
            src_affected_roots.append((f["id"], path))
            break
    for key, f in dst_map.items():
        if f.get("path") == path and f.get("mimeType") == config.FOLDER_MIME:
            dst_affected_roots.append((f["id"], path))
            break

# Loop dry run until simulation matches
dry_iteration = 0
while True:
    dry_iteration += 1
    print(f"Dry run iteration {dry_iteration}...")

    # --- DRY RUN SIMULATION ---
    simulate_copy(dst_map, copy_tasks)
    recalc_folder_hashes(dst_map)

    simulate_delete(dst_map, delete_tasks)
    recalc_folder_hashes(dst_map)

    # --- VALIDATE SIMULATED DST == SRC ---
    # Validate simulated DST == SRC by re-running diff
    copy_list2, delete_list2 = diff(src_map, dst_map)

    # Collect affected paths for selective rescan
    affected_paths = set()
    for f, path in copy_list2 + delete_list2:
        if f["mimeType"] != config.FOLDER_MIME:
            path = os.path.dirname(path)
        affected_paths.add(path)
        current = path
        while current:
            current = os.path.dirname(current)
            if current == "/":
                break
            if current:
                affected_paths.add(current)
    
    for path in affected_paths:
        for key, f in src_map.items():
            if f.get("path") == path and f.get("mimeType") == config.FOLDER_MIME:
                src_affected_roots.append((f["id"], path))
                break
        for key, f in dst_map.items():
            if f.get("path") == path and f.get("mimeType") == config.FOLDER_MIME:
                dst_affected_roots.append((f["id"], path))
                break
    
    if not copy_list2 and not delete_list2:
        print("✅ DRY-RUN SIMULATION: DST matches SRC after simulated copy/delete.")
        break
    else:
        print("❌ DRY-RUN SIMULATION: DST does NOT match SRC. Rescanning DST...")
        # Rescan DST selectively if possible
        src = map_tree(drive, SRC_ROOT, "SRC", selective_roots=src_affected_roots if src_affected_roots else None)
        src_map = src
        dst = map_tree(drive, DST_ROOT, "DST", selective_roots=dst_affected_roots if dst_affected_roots else None)
        dst_map = dst
        # Re-diff
        copy_list, delete_list = diff(src_map, dst_map)
        # Update state tasks
        state["tasks"] = [
            {
                "type": "copy",
                "id": f["id"],
                "path": path,
                "path_id": f.get("path_id"),
                "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                "mimeType": f.get("mimeType"),
                "name": f.get("name"),
                "executed": False
            } for f, path in copy_list
        ] + [
            {
                "type": "delete",
                "id": f["id"],
                "path": path,
                "path_id": f.get("path_id"),
                "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                "mimeType": f.get("mimeType"),
                "executed": False
            } for f, path in delete_list
        ]
        save_state(state_path, state)
        # Update copy_tasks and delete_tasks
        copy_tasks = [task for task in state["tasks"] if task["type"] == "copy"]
        delete_tasks = [task for task in state["tasks"] if task["type"] == "delete"]

print(f"📄 Final COPY: {len(copy_list)}")
print(f"🗑 Final DELETE: {len(delete_list)}")
# Print final tasks like dry run
if copy_tasks:
    print("Final COPY tasks:")
    for task in copy_tasks:
        if task["executed"]:
            print(f"[COPIED] {task['path']}")
        else:
            print(f"[COPY] {task['path']}")
if delete_tasks:
    print("Final DELETE tasks:")
    for task in delete_tasks:
        if task["executed"]:
            print(f"[DELETED] {task['path']}")
        else:
            print(f"[DELETE] {task['path']}")
# Debug details
for task in copy_tasks[:3]:
    logger.debug(f"  COPY {task['path']} (id: {task['id']}, checksum: {task['checksum']})")
for task in delete_tasks[:3]:
    logger.debug(f"  DELETE {task['path']} (id: {task['id']}, checksum: {task['checksum']})")
if len(copy_tasks) > 3 or len(delete_tasks) > 3:
    logger.debug("  ... (showing first 3 each)")

not_executed_copies = [t for t in copy_tasks if not t["executed"]]
not_executed_deletes = [t for t in delete_tasks if not t["executed"]]
if not not_executed_copies and not not_executed_deletes:
    print("✅ MIRROR COMPLETE (no changes needed)")
    exit(0)

ans = input("\nApply real changes now? (yes/no): ").strip().lower()
if ans == "yes":
    config.DRY_RUN = False
    iteration = 0
    while True:
        iteration += 1
        print(f"\n--- REAL EXECUTION ITERATION {iteration} ---")
        folder_mgr = FolderManager(drive, DST_ROOT)

        try:
            execute_copy(
                drive,
                copy_tasks,
                state,
                lambda s: save_state(state_path, s),
                folder_mgr,
                dst_map
            )

            execute_delete(drive, delete_tasks, state, lambda s: save_state(state_path, s), dst_map)
        except Exception as e:
            print(f"❌ Error in iteration {iteration}: {e}")
            break

        # Rescan after execution to check for remaining tasks
        print("🔄 Rescanning after execution...")

        src = map_tree(drive, SRC_ROOT, "SRC", selective_roots=src_affected_roots if src_affected_roots else None)
        src_map = src
        dst = map_tree(drive, DST_ROOT, "DST", selective_roots=dst_affected_roots if dst_affected_roots else None)
        dst_map = dst

        # Re-diff
        copy_list, delete_list = diff(src_map, dst_map)

        if not copy_list and not delete_list:
            print("✅ MIRROR COMPLETE")
            break

        # Prepare new tasks
        state["tasks"] = [
            {
                "type": "copy",
                "id": f["id"],
                "path": path,
                "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                "mimeType": f.get("mimeType"),
                "name": f.get("name"),
                "executed": False
            } for f, path in copy_list
        ] + [
            {
                "type": "delete",
                "id": f["id"],
                "path": path,
                "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                "mimeType": f.get("mimeType"),
                "executed": False
            } for f, path in delete_list
        ]
        save_state(state_path, state)
        copy_tasks = [task for task in state["tasks"] if task["type"] == "copy"]
        delete_tasks = [task for task in state["tasks"] if task["type"] == "delete"]
else:
    print("❌ Real execution cancelled. Only dry-run was performed.")
