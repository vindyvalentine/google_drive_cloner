import hashlib
from config import FOLDER_MIME

def simulate_copy(dst_map, copy_tasks):
    """
    Simulate copy: add/update dst_map with copy_tasks (tuple key, dict value).
    """
    for task in copy_tasks:
        key = (task["path"], task.get("checksum"))
        # Simulate file/folder copy (for dry-run, just update map)
        dst_map[key] = {
            "id": task["id"],
            "md5Checksum": task.get("checksum") if task["mimeType"] != FOLDER_MIME else None,
            "mimeType": task["mimeType"],
            "name": task.get("name"),
            # md5Folder will be recalculated later
        }

def simulate_delete(dst_map, delete_tasks):
    """
    Simulate delete: for each task, find items with matching path, delete if checksum still matches.
    """
    for task in delete_tasks:
        path = task["path"]
        checksum = task.get("checksum")
        mime = task.get("mimeType")
        matching_keys = [k for k in dst_map if k[0] == path]
        for k in matching_keys:
            f = dst_map[k]
            if mime == FOLDER_MIME:
                current_checksum = f.get("md5Folder") or f["id"]
            else:
                current_checksum = f.get("md5Checksum")
            if current_checksum == checksum:
                # Checksum matches, still needs delete
                del dst_map[k]
                # If deleting a folder, remove all subitems
                if mime == "application/vnd.google-apps.folder":
                    prefix = path + "/"
                    to_del = [k2 for k2 in dst_map if k2[0].startswith(prefix)]
                    for k2 in to_del:
                        del dst_map[k2]

def recalc_folder_hashes(dst_map):
    """
    Recalculate md5Folder for all folders in dst_map after simulated copy/delete.
    """
    # Build folder_children: key=(path, id), value=list of child keys
    folder_children = {}
    for key, f in dst_map.items():
        if f["mimeType"] == FOLDER_MIME:
            folder_children.setdefault(key, [])
    for key, f in dst_map.items():
        parent_path = "/".join(key[0].split("/")[:-1])
        for folder_key in folder_children:
            if folder_key[0] == parent_path:
                folder_children[folder_key].append(key)
    # Bottom-up: sort by path length descending
    folder_hashes = {}
    for folder_key, children in sorted(folder_children.items(), key=lambda x: -len(x[0][0])):
        child_hashes = []
        for child_key in sorted(children):
            child = dst_map.get(child_key)
            if child and child.get("mimeType") == FOLDER_MIME:
                h = folder_hashes.get(child_key, "")
            else:
                h = child.get("md5Checksum") if child else ""
            child_hashes.append(f"{child_key[0]}|{h}")
        md5 = hashlib.md5(";".join(child_hashes).encode("utf-8")).hexdigest() if child_hashes else None
        folder_hashes[folder_key] = md5
        if folder_key in dst_map:
            dst_map[folder_key]["md5Folder"] = md5
