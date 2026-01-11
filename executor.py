 
from retry import retry
from googleapiclient.errors import HttpError
import config
import sys

def execute_copy(drive, copy_list, state, save_state, folder_mgr, dst_map):
    total = len(copy_list)
    dry_actions = []
    completed = 0
    for idx, task in enumerate(copy_list, 1):
        if task.get("executed"):
            print(f"[COPIED] {task['path']}", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            continue
        # Checksum/folder hash validation: skip if destination already matches
        dst = dst_map.get((task['path'], task.get('checksum'), task.get('path_id')))
        if dst:
            task["executed"] = True
            save_state(state)
            print(f"[SKIP] {task['path']} (already up to date)", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            continue
        parent_id = task["path_id"].split("/")[0]
        if task.get("mimeType") == config.FOLDER_MIME:
            folder_mgr.ensure(task["path"], parent_id=parent_id, is_folder=True)
        else:
            parent = folder_mgr.ensure(task["path"], parent_id=parent_id, is_folder=False)
            print(f"Copying {task['id']} to parent {parent}")
            retry(lambda: drive.files().copy(
                fileId=task["id"],
                body={"name": task.get("name", "<unknown>"), "parents": [parent]},
                supportsAllDrives=True
            ).execute())
        task["executed"] = True
        save_state(state)
        completed += 1

def execute_delete(drive, delete_list, state=None, save_state_cb=None, dst_map=None):
    total = len(delete_list)
    dry_actions = []
    completed = 0
    for idx, task in enumerate(delete_list, 1):
        if task.get("executed"):
            print(f"[DELETED] {task['path']}", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            continue
        name = task.get("path")
        if config.DRY_RUN:
            msg = f"[DRY] DELETE {name}"
            dry_actions.append(msg)
            print(msg, file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            print(f"DELETE {name} ({completed}/{total})", file=sys.stderr)
            continue
        try:
            retry(lambda: drive.files().delete(
                fileId=task["id"],
                supportsAllDrives=True
            ).execute())
        except HttpError as e:
            if e.resp.status == 404:
                # File not found, already deleted
                pass
            else:
                raise
        task["executed"] = True
        if save_state_cb:
            save_state_cb(state)
        print(f"[DELETED] {name}", file=sys.stderr)
        try:
            sys.stderr.flush()
        except Exception:
            pass
        completed += 1
