from tqdm import tqdm
from retry import retry
from googleapiclient.errors import HttpError
import config
import sys

def execute_copy(drive, copy_list, state, save_state, folder_mgr, dst_map):
    total = len(copy_list)
    dry_actions = []
    with tqdm(total=total, desc="COPY", leave=True, file=sys.stderr) as pbar:
        for task in copy_list:
            if task.get("executed"):
                tqdm.write(f"[COPIED] {task['path']}", file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                continue
            # Checksum/folder hash validation: skip if destination already matches
            dst = dst_map.get((task['path'], task.get('checksum'), task.get('path_id')))
            if dst:
                task["executed"] = True
                save_state(state)
                tqdm.write(f"[SKIP] {task['path']} (already up to date)", file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                continue
            if config.DRY_RUN:
                name = task.get("name") or "<unknown>"
                pbar.set_description(f"COPY {name}")
                pbar.refresh()
                msg = f"[DRY] COPY {task['path']}"
                dry_actions.append(msg)
                tqdm.write(msg, file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                pbar.set_description("COPY")
                continue
            parent = folder_mgr.ensure(task["path"])
            print(f"Copying {task['id']} to parent {parent}")
            retry(lambda: drive.files().copy(
                fileId=task["id"],
                body={"name": task.get("name", "<unknown>"), "parents": [parent]},
                supportsAllDrives=True
            ).execute())
            task["executed"] = True
            save_state(state)
            pbar.update(1)
            pbar.set_description("COPY")

def execute_delete(drive, delete_list, state=None, save_state_cb=None, dst_map=None):
    total = len(delete_list)
    dry_actions = []
    with tqdm(total=total, desc="DELETE", leave=True, file=sys.stderr) as pbar:
        for task in delete_list:
            if task.get("executed"):
                tqdm.write(f"[DELETED] {task['path']}", file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                continue
            if config.DRY_RUN:
                # In dry run, check if still needs delete
                dst = dst_map.get((task['path'], task.get('checksum'), task.get('path_id')))
                if not dst:
                    task["executed"] = True
                    save_state_cb(state)
                    tqdm.write(f"[SKIP DELETE] {task['path']} (already deleted or changed)", file=sys.stderr)
                    try:
                        sys.stderr.flush()
                    except Exception:
                        pass
                    pbar.update(1)
                    continue
            name = task.get("path")
            if config.DRY_RUN:
                pbar.set_description(f"DELETE {name}")
                pbar.refresh()
                msg = f"[DRY] DELETE {name}"
                dry_actions.append(msg)
                tqdm.write(msg, file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                pbar.set_description("DELETE")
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
            tqdm.write(f"[DELETED] {name}", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            pbar.update(1)
