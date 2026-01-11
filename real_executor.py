
from task_helpers import make_tasks
import config
from folder import FolderManager
from executor import execute_copy, execute_delete
from scanner import map_tree
from diff import diff
from state import save_state
from models import MapType, State, Task

def run_real_execution(
    drive: any,
    SRC_ROOT: str,
    DST_ROOT: str,
    state: State,
    state_path: str,
    original_dst_map: MapType,
    src_affected_roots: list,
    dst_affected_roots: list
) -> None:
    config.DRY_RUN = False
    iteration = 0
    while True:
        iteration += 1
        print(f"\n--- REAL EXECUTION ITERATION {iteration} ---")
        folder_mgr = FolderManager(drive, DST_ROOT)
        tasks = state.tasks
        try:
            for task in tasks:
                if task.type == "copy":
                    execute_copy(
                        drive,
                        [task],
                        state,
                        lambda s: save_state(state_path, s),
                        folder_mgr,
                        original_dst_map
                    )
                elif task.type == "delete":
                    execute_delete(
                        drive,
                        [task],
                        state,
                        lambda s: save_state(state_path, s),
                        original_dst_map
                    )
        except Exception as e:
            print(f"❌ Error in iteration {iteration}: {e}")
            break
        print("🔄 Rescanning after execution...")
        src_map = map_tree(drive, SRC_ROOT, "SRC", selective_roots=src_affected_roots)
        dst_map = map_tree(drive, DST_ROOT, "DST", selective_roots=dst_affected_roots)
        copy_list, delete_list = diff(src_map, dst_map)
        # Abandon copy_list
        copy_list = []
        if not copy_list and not delete_list:
            print("✅ MIRROR COMPLETE")
            break
        state.tasks += make_tasks("copy", copy_list) + make_tasks("delete", delete_list)
        save_state(state_path, state)
