from config import FOLDER_MIME

def key_for(f, key):
    path = key[0]
    if f["mimeType"] == FOLDER_MIME:
        return (path, f.get("md5Folder"))
    else:
        return (path, f.get("md5Checksum"))

def diff(src, dst):
    to_copy, to_delete = [], []


    # Build lists of keys
    src_keys = [key_for(f, p) for p, f in src.items()]
    dst_keys = [key_for(f, p) for p, f in dst.items()]

    # Copy: if key not in dst, need to copy
    for p, f in src.items():
        key = key_for(f, p)
        if key not in dst_keys:
            if f["mimeType"] != FOLDER_MIME:  # Only copy files, folders are created by ensure
                to_copy.append((f, p[0]))

    # Delete: if key in dst but not in src, need to delete
    for p, f in dst.items():
        key = key_for(f, p)
        if key not in src_keys:
            # Skip deleting folders with contents to preserve structure
            if f["mimeType"] == FOLDER_MIME and f.get("md5Folder") is not None:
                continue
            to_delete.append((f, p[0]))

    return to_copy, to_delete
