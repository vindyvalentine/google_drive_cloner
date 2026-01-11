from config import FOLDER_MIME
from collections import Counter

def key_for(f, key):
    path = key[0]
    if f["mimeType"] == FOLDER_MIME:
        return (path, f.get("md5Folder"))
    else:
        return (path, f.get("md5Checksum"))

def diff(src, dst):
    to_copy, to_delete = [], []

    # Build counters of keys
    src_counts = Counter(key_for(f, p) for p, f in src.items())
    dst_counts = Counter(key_for(f, p) for p, f in dst.items())

    # Copy: if dst has fewer than src, need to copy the difference
    copy_added = {}
    for p, f in src.items():
        key = key_for(f, p)
        diff_count = src_counts[key] - dst_counts[key]
        if diff_count > 0 and copy_added.get(key, 0) < diff_count:
            copy_added[key] = copy_added.get(key, 0) + 1
            if f["mimeType"] != FOLDER_MIME:  # Only copy files, folders are created by ensure
                to_copy.append((f, p[0]))
            elif f["mimeType"] == FOLDER_MIME and f.get("md5Folder") is None:
                # For folders with no md5Folder, we may need to create empty folders
                to_copy.append((f, p[0]))

    # Delete: if src has fewer than dst, need to delete the difference
    deleted = {}
    for p, f in dst.items():
        key = key_for(f, p)
        diff_count = dst_counts[key] - src_counts[key]
        if diff_count > 0 and deleted.get(key, 0) < diff_count:
            deleted[key] = deleted.get(key, 0) + 1
            # Skip deleting folders with contents to preserve structure
            if f["mimeType"] == FOLDER_MIME and f.get("md5Folder") is not None:
                continue
            to_delete.append((f, p[0]))

    return to_copy, to_delete
