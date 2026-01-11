
from typing import Iterable, Optional
from retry import retry
from config import FOLDER_MIME
from tqdm import tqdm
from models import MapEntry, MapType

def list_files(drive, folder_id):
    files = []
    token = None

    while True:
        r = retry(lambda: drive.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields="nextPageToken,files(id,name,mimeType,md5Checksum)",
            pageToken=token,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
            pageSize=1000
        ).execute())

        files.extend(r["files"])
        token = r.get("nextPageToken")
        if not token:
            break

    return files

def map_tree(
    drive: any,
    root_id: str,
    label: str,
    selective_roots: Optional[list] = None
) -> MapType:
    import hashlib
    tree: MapType = {}
    folder_children = {}  # key: (path, id), value: list of child keys
    if isinstance(selective_roots, Iterable):
        if len(selective_roots) > 0:
            stack = list(selective_roots)
            label += " (selective)"
        else:
            return {}
    else:
        stack = [(root_id, "", "")]
    scanned = 0
    pbar = tqdm(desc=f"{label} scanning", unit=" files")
    initial_tree_len = 0

    while stack:
        stack_data = stack.pop()
        if len(stack_data) == 2:
            fid, path = stack_data
            parent = ""
        else:
            fid, path, parent = stack_data
        files = list_files(drive, fid)
        scanned += 1

        folder_key = (path, fid, f"{parent}/{fid}")
        folder_children.setdefault(folder_key, [])

        for f in files:
            full = f"{path}/{f['name']}"
            path_id = f"{fid}/{f['id']}"
            if f["mimeType"] == FOLDER_MIME:
                key = (full, f["id"], path_id)
                entry = MapEntry(
                    id=f["id"],
                    path=full,
                    path_id=path_id,
                    name=f.get("name"),
                    checksum=f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                    mimeType=f.get("mimeType"),
                    md5Checksum=f.get("md5Checksum"),
                    md5Folder=None,
                )
                tree[key] = entry
                folder_children[folder_key].append(key)
                stack.append((f["id"], full, fid))
            else:
                key = (full, f.get("md5Checksum"), path_id)
                entry = MapEntry(
                    id=f["id"],
                    path=full,
                    path_id=path_id,
                    name=f.get("name"),
                    checksum=f.get("md5Checksum") or f.get("md5Folder") or f["id"],
                    mimeType=f.get("mimeType"),
                    md5Checksum=f.get("md5Checksum"),
                    md5Folder=None,
                )
                tree[key] = entry
                folder_children[folder_key].append(key)

        pbar.update(len(tree) - initial_tree_len)
        initial_tree_len = len(tree)
        pbar.set_postfix(folders=scanned)

    # Compute md5Folder for each folder (bottom-up)
    folder_hashes = {}
    # Sort folders by path length descending (deepest first)
    for folder_key, children in sorted(folder_children.items(), key=lambda x: -len(x[0][0])):
        child_hashes = []
        for child_key in sorted(children):
            child = tree.get(child_key)
            if child and child.mimeType == FOLDER_MIME:
                # Folder: use its md5Folder
                h = folder_hashes.get(child_key, "")
            else:
                # File: use its md5Checksum
                h = child.md5Checksum if child else ""
            child_hashes.append(f"{child_key[0]}|{h}")
        md5 = hashlib.md5(";".join(child_hashes).encode("utf-8")).hexdigest() if child_hashes else None
        folder_hashes[folder_key] = md5
        # Set md5Folder in the folder's dict
        if folder_key in tree:
            tree[folder_key].md5Folder = md5

    pbar.close()

    if not tree and selective_roots is None:
        print(f"⚠️  WARNING: {label} is empty or inaccessible.")
        confirm = input(f"Continue with empty {label}? (yes/no): ").strip().lower()
        if confirm != "yes":
            exit(f"❌ Aborted: {label} is empty or inaccessible.")

    return tree
