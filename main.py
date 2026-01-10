from auth import get_drive
import config
from validate import validate_folder
from scanner import map_tree
from diff import diff
from state import *
from folder import FolderManager
from executor import execute_copy, execute_delete

drive = get_drive()
print("✅ Drive API ready")

SRC_ROOT = input("SRC Folder ID: ").strip()
DST_ROOT = input("DST Folder ID: ").strip()

if input("MODE MIRROR EXACT (rsync-style). Lanjut? (yes/no): ").lower() != "yes":
    exit("❌ Dibatalkan")

validate_folder(drive, SRC_ROOT, "SRC")
validate_folder(drive, DST_ROOT, "DST")

state = load_state(config.STATE_FILE)

src_snap = load_snapshot(config.SRC_SNAPSHOT)
dst_snap = load_snapshot(config.DST_SNAPSHOT)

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
    src_map = map_tree(drive, SRC_ROOT, "SRC")
    save_snapshot(config.SRC_SNAPSHOT, src_map)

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
    dst_map = map_tree(drive, DST_ROOT, "DST")
    save_snapshot(config.DST_SNAPSHOT, dst_map)

copy_list, delete_list = diff(src_map, dst_map)

print(f"\n📄 COPY  : {len(copy_list)}")
print(f"🗑 DELETE: {len(delete_list)}")

if len(delete_list) > config.MAX_DELETE:
    exit("❌ Delete melebihi batas aman")

# --- Mandatory dry-run first ---
config.DRY_RUN = True
print("\n--- DRY RUN (tidak melakukan perubahan nyata) ---")
folder_mgr = FolderManager(drive, DST_ROOT)

execute_copy(
    drive,
    copy_list,
    state,
    lambda s: save_state(config.STATE_FILE, s),
    folder_mgr
)

execute_delete(drive, delete_list)

# Ask user whether to perform real execution
ans = input("\nJalankan perubahan nyata sekarang? (yes/no): ").strip().lower()
if ans == "yes":
    config.DRY_RUN = False
    # recreate manager to avoid cached DRY_ ids
    folder_mgr = FolderManager(drive, DST_ROOT)

    execute_copy(
        drive,
        copy_list,
        state,
        lambda s: save_state(config.STATE_FILE, s),
        folder_mgr
    )

    execute_delete(drive, delete_list)

    print("✅ MIRROR COMPLETE")
else:
    print("❌ Eksekusi nyata dibatalkan. Hanya dry-run yang dijalankan.")
