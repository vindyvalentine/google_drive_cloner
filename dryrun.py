
from task_helpers import make_tasks
import config
import os
from copy import deepcopy
from simulate_dryrun import simulate_copy, simulate_delete
from diff import diff
from state import save_state
from models import State, Task, MapType

def run_dryrun(src_map: MapType, dst_map: MapType, state: State, state_path: str) -> State:
    dry_iteration = 0
    tasks = deepcopy(state.tasks)
    while True:
        dry_iteration += 1
        print(f"Dry run iteration {dry_iteration}...")
        # Simulate all tasks in order
        for task in tasks:
            if task.type == "copy":
                simulate_copy(dst_map, [task])
            elif task.type == "delete":
                simulate_delete(dst_map, [task])
        # Check if DST matches SRC
        copy_list, delete_list = diff(src_map, dst_map)
        if not copy_list and not delete_list:
            print("✅ DRY-RUN SIMULATION: DST matches SRC after simulated copy/delete.")
            break
        # Add new tasks in order
        new_tasks = make_tasks("copy", copy_list) + make_tasks("delete", delete_list)
        state.tasks += new_tasks
        save_state(state_path, state)
        tasks = new_tasks
        print("❌ DRY-RUN SIMULATION: DST does NOT match SRC. Rescanning DST...")
    return state
