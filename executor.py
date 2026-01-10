from tqdm import tqdm
from retry import retry
import config
import sys

def execute_copy(drive, copy_list, state, save_state, folder_mgr):
    total = len(copy_list)
    dry_actions = []
    with tqdm(total=total, desc="COPY", leave=True, file=sys.stderr) as pbar:
        for src, path in copy_list:
            checksum = src.get("md5Checksum")
            if state.get(path) == checksum:
                tqdm.write(f"[COPIED] {path}", file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                continue
            parent = folder_mgr.ensure(path)
            if config.DRY_RUN:
                name = src.get("name") or "<unknown>"
                pbar.set_description(f"COPY {name}")
                pbar.refresh()
                msg = f"[DRY] COPY {path}"
                dry_actions.append(msg)
                tqdm.write(msg, file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                pbar.set_description("COPY")
                continue
            retry(lambda: drive.files().copy(
                fileId=src["id"],
                body={"name": src["name"], "parents": [parent]},
                supportsAllDrives=True
            ).execute())
            state[path] = checksum
            save_state(state)
            pbar.update(1)
            pbar.set_description("COPY")

def execute_delete(drive, delete_list, state=None, save_state_cb=None):
    total = len(delete_list)
    dry_actions = []
    with tqdm(total=total, desc="DELETE", leave=True, file=sys.stderr) as pbar:
        for f, path in delete_list:
            name = path or (f.get('name') if isinstance(f, dict) else str(f))
            if config.DRY_RUN:
                pbar.set_description(f"DELETE {name}")
                pbar.refresh()
                msg = f"[DRY] DELETE {path}"
                dry_actions.append(msg)
                tqdm.write(msg, file=sys.stderr)
                try:
                    sys.stderr.flush()
                except Exception:
                    pass
                pbar.update(1)
                pbar.set_description("DELETE")
                continue
            retry(lambda: drive.files().delete(
                fileId=f["id"],
                supportsAllDrives=True
            ).execute())
            if state is not None and path in state:
                try:
                    del state[path]
                    if save_state_cb:
                        save_state_cb(state)
                except Exception:
                    pass
            tqdm.write(f"[DELETED] {path}", file=sys.stderr)
            try:
                sys.stderr.flush()
            except Exception:
                pass
            pbar.update(1)
