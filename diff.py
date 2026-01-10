from config import FOLDER_MIME

def diff(src, dst):
    to_copy, to_delete = [], []

    for path, f in src.items():
        if f["mimeType"] != FOLDER_MIME:
            d = dst.get(path)
            if not d or f.get("md5Checksum") != d.get("md5Checksum"):
                to_copy.append((f, path))

    for path, f in dst.items():
        if path not in src:
            to_delete.append((f, path))

    return to_copy, to_delete
