from task_helpers import make_tasks
from utils import format_age

# Refactored imports
from auth import get_drive
import config
import logging
from validate import validate_folder
from snapshot_manager import ensure_dirs, get_snapshots, handle_snapshot, get_state
from scanner import map_tree
from dryrun import run_dryrun
from real_executor import run_real_execution
from copy import deepcopy
src_affected_roots = set()
dst_affected_roots = set()

# Setup logging
logging.basicConfig(level=logging.WARNING, format='%(message)s')
logger = logging.getLogger(__name__)

# To enable debug output (IDs, checksums): uncomment below
# logging.getLogger().setLevel(logging.DEBUG)

drive = get_drive()
print("✅ Drive API ready")

def _prompt_with_default(prompt, default=None):
    if default and default.strip():
        return default
    return input(f"{prompt}: ").strip()

ensure_dirs()
SRC_ROOT = _prompt_with_default("SRC Folder ID", getattr(config, "SRC_ROOT", None))
DST_ROOT = _prompt_with_default("DST Folder ID", getattr(config, "DST_ROOT", None))

validate_folder(drive, SRC_ROOT, "SRC")
validate_folder(drive, DST_ROOT, "DST")

src_snap, dst_snap = get_snapshots(drive, SRC_ROOT, DST_ROOT)
src_snap, src_map = handle_snapshot(drive, SRC_ROOT, "SRC", src_snap, map_tree)
dst_snap, dst_map = handle_snapshot(drive, DST_ROOT, "DST", dst_snap, map_tree)
original_dst_map = deepcopy(dst_map)
state, state_path = get_state(src_snap, dst_snap)

# Initialize state with unified task structure if not already present
from diff import diff
if not state or "tasks" not in state:
    copy_list, delete_list = diff(src_map, dst_map)
    if len(delete_list) > config.MAX_DELETE:
        exit("❌ Delete exceeds safe limit")
    state = {
        "tasks": make_tasks("copy", copy_list) + make_tasks("delete", delete_list)
    }
    from state import save_state
    save_state(state_path, state)

config.DRY_RUN = True

# Collect affected roots
import os
src_affected_roots = set()
dst_affected_roots = set()
affected_paths = set()
for task in state["tasks"]:
    path = task["path"]
    if task["mimeType"] != config.FOLDER_MIME:
        path = os.path.dirname(task["path"])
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
        if key[0] == path and f.get("mimeType") == config.FOLDER_MIME:
            src_affected_roots.add((f["id"], path, key[2]))
            break
    for key, f in dst_map.items():
        if key[0] == path and f.get("mimeType") == config.FOLDER_MIME:
            dst_affected_roots.add((f["id"], path, key[2]))
            break

# Run dryrun
state = run_dryrun(src_map, dst_map, state, state_path)

# Print summary
copy_tasks = [task for task in state["tasks"] if task["type"] == "copy"]
delete_tasks = [task for task in state["tasks"] if task["type"] == "delete"]
print(f"📄 Final COPY: {len(copy_tasks)}")
print(f"🗑 Final DELETE: {len(delete_tasks)}")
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

not_executed_copies = [t for t in copy_tasks if not t["executed"]]
not_executed_deletes = [t for t in delete_tasks if not t["executed"]]
if not not_executed_copies and not not_executed_deletes:
    print("✅ MIRROR COMPLETE (no changes needed)")
    exit(0)

ans = input("\nApply real changes now? (yes/no): ").strip().lower()
if ans == "yes":
    run_real_execution(drive, SRC_ROOT, DST_ROOT, state, state_path, original_dst_map, src_affected_roots, dst_affected_roots)
else:
    print("❌ Real execution cancelled. Only dry-run was performed.")
