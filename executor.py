from tqdm import tqdm
from retry import retry
import config

def execute_copy(drive, copy_list, state, save_state, folder_mgr):
    for src, path in tqdm(copy_list, desc="COPY"):
        checksum = src.get("md5Checksum")
        if state.get(path) == checksum:
            continue

        parent = folder_mgr.ensure(path)

        if config.DRY_RUN:
            print(f"[DRY] COPY {path}")
            continue

        retry(lambda: drive.files().copy(
            fileId=src["id"],
            body={"name": src["name"], "parents": [parent]},
            supportsAllDrives=True
        ).execute())

        state[path] = checksum
        save_state(state)

def execute_delete(drive, delete_list):
    for f in tqdm(delete_list, desc="DELETE"):
        if config.DRY_RUN:
            print(f"[DRY] DELETE {f['name']}")
            continue

        retry(lambda: drive.files().delete(
            fileId=f["id"],
            supportsAllDrives=True
        ).execute())
