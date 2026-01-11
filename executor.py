 


from folder import FolderManager
from retry import retry
from googleapiclient.errors import HttpError
import config
import sys
from models import Task
from typing import List, Callable, Any

def execute_copy(
    drive: Any,
    copy_list: List[Task],
    state: Any,
    save_state: Callable[[Any], None],
    folder_mgr: FolderManager,
    dst_map: dict
) -> None:
    total = len(copy_list)
    dry_actions = []
    completed = 0
    for idx, task in enumerate(copy_list, 1):
        if task.executed:
            print(f"[COPIED] {task.path}", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            continue
        dst = dst_map.get((task.path, task.checksum, task.path_id))
        if dst:
            task.executed = True
            save_state(state)
            print(f"[SKIP] {task.path} (already up to date)", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            continue
        parent_id = task.path_id.split("/")[0]
        if task.mimeType == config.FOLDER_MIME:
            folder_mgr.ensure(task.path, parent_id=parent_id, is_folder=True)
        else:
            parent = folder_mgr.ensure(task.path, parent_id=parent_id, is_folder=False)
            retry(lambda: drive.files().copy(
                fileId=task.id,
                body={"name": task.name or "<unknown>", "parents": [parent]},
                supportsAllDrives=True
            ).execute())
        task.executed = True
        save_state(state)
        completed += 1
        print(f"[COPIED] {task.path}", file=sys.stderr)

def execute_delete(
    drive: Any,
    delete_list: List[Task],
    state: Any = None,
    save_state_cb: Callable[[Any], None] = None,
    dst_map: dict = None
) -> None:
    total = len(delete_list)
    dry_actions = []
    completed = 0
    for idx, task in enumerate(delete_list, 1):
        if task.executed:
            print(f"[DELETED] {task.path}", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            continue
        if config.DRY_RUN:
            msg = f"[DRY] DELETE {task.path}"
            dry_actions.append(msg)
            print(msg, file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            completed += 1
            print(f"DELETE {task.path} ({completed}/{total})", file=sys.stderr)
            continue
        try:
            retry(lambda: drive.files().delete(
                fileId=task.id,
                supportsAllDrives=True
            ).execute())
        except HttpError as e:
            if e.resp.status == 404:
                pass
            else:
                raise
        task.executed = True
        if save_state_cb:
            save_state_cb(state)
        completed += 1
        print(f"[DELETED] {task.path}", file=sys.stderr)