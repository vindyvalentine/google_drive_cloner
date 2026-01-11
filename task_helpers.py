def make_task(task_type, f, path):
    return {
        "type": task_type,
        "id": f["id"],
        "path": path,
        "path_id": f.get("path_id"),
        "checksum": f.get("md5Checksum") or f.get("md5Folder") or f["id"],
        "mimeType": f.get("mimeType"),
        "name": f.get("name"),
        "executed": False
    }

def make_tasks(task_type, file_path_list):
    return [make_task(task_type, f, path) for f, path in file_path_list]
