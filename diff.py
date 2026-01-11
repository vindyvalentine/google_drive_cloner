
from config import FOLDER_MIME
from collections import Counter
from typing import Tuple, List, Dict
from models import MapEntry, MapType

def key_for(f: MapEntry, key: Tuple[str, str, str]) -> Tuple[str, str | None]:
    path = key[0]
    if f.mimeType == FOLDER_MIME:
        return (path, getattr(f, "md5Folder", None))
    else:
        return (path, getattr(f, "checksum", None))

def diff(
    src: MapType,
    dst: MapType
) -> Tuple[List[Tuple[MapEntry, str]], List[Tuple[MapEntry, str]]]:
    to_copy: List[Tuple[MapEntry, str]] = []
    to_delete: List[Tuple[MapEntry, str]] = []

    src_counts = Counter(key_for(f, p) for p, f in src.items())
    dst_counts = Counter(key_for(f, p) for p, f in dst.items())

    copy_added: Dict[Tuple[str, str | None], int] = {}
    for p, f in src.items():
        key = key_for(f, p)
        diff_count = src_counts[key] - dst_counts[key]
        if diff_count > 0 and copy_added.get(key, 0) < diff_count:
            copy_added[key] = copy_added.get(key, 0) + 1
            if f.mimeType != FOLDER_MIME:
                to_copy.append((f, p[0]))
            elif f.mimeType == FOLDER_MIME and f.md5Folder is None:
                to_copy.append((f, p[0]))

    deleted: Dict[Tuple[str, str | None], int] = {}
    for p, f in dst.items():
        key = key_for(f, p)
        diff_count = dst_counts[key] - src_counts[key]
        if diff_count > 0 and deleted.get(key, 0) < diff_count:
            deleted[key] = deleted.get(key, 0) + 1
            if f.mimeType == FOLDER_MIME and f.md5Folder is not None:
                continue
            to_delete.append((f, p[0]))

    return to_copy, to_delete
