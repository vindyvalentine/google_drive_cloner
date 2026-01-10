from retry import retry
from config import FOLDER_MIME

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

def map_tree(drive, root_id, label):
    tree = {}
    stack = [(root_id, "")]
    scanned = 0

    while stack:
        fid, path = stack.pop()
        files = list_files(drive, fid)
        scanned += 1

        if scanned % 10 == 0:
            print(f"  📁 {label} scanned folders: {scanned}, files: {len(tree)}")

        for f in files:
            full = f"{path}/{f['name']}"
            tree[full] = f
            if f["mimeType"] == FOLDER_MIME:
                stack.append((f["id"], full))

    if not tree:
        exit(f"❌ {label} kosong / tidak bisa diakses")

    return tree
