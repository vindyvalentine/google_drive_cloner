
import hashlib
from typing import Tuple
from config import FOLDER_MIME, DST_ROOT
from uuid import uuid4
from models import MapType, Task, MapEntry

def ensure_folder_exists(dst_map: MapType, path: str, is_folder: bool) -> str:
    parent = DST_ROOT
    norm_path = path.strip("/")

    if is_folder:
        # Treat as folder path: use all parts
        parts = norm_path.split("/") if norm_path else []
    else:
        # Treat as file path: use all but last part
        parts = norm_path.split("/")[:-1] if norm_path else []
    
    cur = ""
    current_parent_id = parent
    for p in parts:
        cur += "/" + p
        try:
            parent_key = next(key for key, val in dst_map.items() if val.path == cur)
        except StopIteration:
            new_folder_id = uuid4().hex
            parent_key = (cur, new_folder_id, f"{current_parent_id}/{new_folder_id}")
        
            # Create new folder
            dst_map[parent_key] = MapEntry(
                id=new_folder_id,
                path=cur,
                path_id=f"{current_parent_id}/{new_folder_id}",
                name=p,
                md5Checksum=None,
                mimeType=FOLDER_MIME,
                md5Folder=None,
                checksum=new_folder_id
            )

        parent = parent_key[1]
        current_parent_id = parent
    return parent

def simulate_copy(dst_map: MapType, copy_tasks: list[Task]) -> None:
    for task in copy_tasks:
        if task.mimeType == FOLDER_MIME:
            parent_id = ensure_folder_exists(dst_map, task.path, True)
        else:
            parent_id = ensure_folder_exists(dst_map, task.path, False)

        key = (task.path, task.checksum, f"{parent_id}/{task.id}")
        dst_map[key] = MapEntry(
            id=task.id,
            path=task.path,
            path_id=f"{parent_id}/{task.path_id}",
            name=task.name,
            md5Checksum=task.checksum if task.mimeType != FOLDER_MIME else None,
            mimeType=task.mimeType,
            md5Folder=None,
            checksum=task.checksum
        )
        recalc_folder_hashes(dst_map)

def simulate_delete(dst_map: MapType, delete_tasks: list[Task]) -> None:
    for task in delete_tasks:
        path_id = task.path_id
        checksum = task.checksum
        mime = task.mimeType
        matching_keys = [k for k in dst_map if k[2] == path_id]
        for k in matching_keys:
            f = dst_map[k]
            if mime == FOLDER_MIME:
                current_checksum = f.md5Folder or f.id
            else:
                current_checksum = f.md5Checksum
            if current_checksum == checksum:
                del dst_map[k]
        recalc_folder_hashes(dst_map)


def recalc_folder_hashes(dst_map: MapType) -> None:
    """
    Recalculate md5Folder for all folders in dst_map after simulated copy/delete.
    """
    folder_children: dict[Tuple[str, str, str], list[Tuple[str, str, str]]] = {}
    for key, f in dst_map.items():
        if f.mimeType == FOLDER_MIME:
            folder_children.setdefault(key, [])
    for key, f in dst_map.items():
        parent_id = f.path_id.split("/")[0]
        for folder_key in folder_children:
            folder_id = folder_key[2].split("/")[1]
            if folder_id == parent_id:
                folder_children[folder_key].append(key)
    folder_hashes = {}
    for folder_key, children in sorted(folder_children.items(), key=lambda x: -len(x[0][0])):
        child_hashes = []
        for child_key in sorted(children):
            child = dst_map.get(child_key)
            if child and child.mimeType == FOLDER_MIME:
                h = folder_hashes.get(child_key, "")
            else:
                h = child.md5Checksum if child else ""
            child_hashes.append(f"{child_key[0]}|{h}")
        md5 = hashlib.md5(";".join(child_hashes).encode("utf-8")).hexdigest() if child_hashes else None
        folder_hashes[folder_key] = md5
        if folder_key in dst_map:
            dst_map[folder_key].md5Folder = md5
