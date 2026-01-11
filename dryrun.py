from task_helpers import make_tasks
import config
import os
from copy import deepcopy
from simulate_dryrun import simulate_copy, simulate_delete
from diff import diff
from state import save_state

def run_dryrun(src_map, dst_map, state, state_path):
    copy_tasks = [t for t in state["tasks"] if t["type"] == "copy"]
    delete_tasks = [t for t in state["tasks"] if t["type"] == "delete"]
    new_copy_tasks = deepcopy(copy_tasks)
    new_delete_tasks = deepcopy(delete_tasks)
    dry_iteration = 0
    while True:
        dry_iteration += 1
        print(f"Dry run iteration {dry_iteration}...")
        simulate_copy(dst_map, new_copy_tasks)
        simulate_delete(dst_map, new_delete_tasks)
        new_copy_tasks = []
        new_delete_tasks = []
        copy_list, delete_list = diff(src_map, dst_map)
        if not copy_list and not delete_list:
            print("✅ DRY-RUN SIMULATION: DST matches SRC after simulated copy/delete.")
            break
        new_copy_tasks = make_tasks("copy", copy_list)
        new_delete_tasks = make_tasks("delete", delete_list)
        state["tasks"] += new_copy_tasks + new_delete_tasks
        save_state(state_path, state)
        print("❌ DRY-RUN SIMULATION: DST does NOT match SRC. Rescanning DST...")
    return state
