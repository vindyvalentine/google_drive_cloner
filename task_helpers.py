


from typing import Any, Dict, List, Tuple
from models import MapEntry, Task

def make_task(task_type: str, f: MapEntry, path: str) -> Task:
    return Task(
        type=task_type,
        id=f.id,
        path=path,
        path_id=f.path_id,
        checksum=f.checksum or f.md5Folder or f.id,
        mimeType=f.mimeType,
        name=f.name,
        executed=False
    )


def make_tasks(task_type: str, file_path_list: List[Tuple[MapEntry, str]]) -> List[Task]:
    return [make_task(task_type, f, path) for f, path in file_path_list]
