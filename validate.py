from retry import retry
from config import FOLDER_MIME

def validate_folder(drive, fid, label):
    meta = retry(lambda: drive.files().get(
        fileId=fid,
        fields="id,name,mimeType,trashed",
        supportsAllDrives=True
    ).execute())

    if meta.get("trashed"):
        exit(f"❌ {label} folder di-trash")

    if meta["mimeType"] != FOLDER_MIME:
        exit(f"❌ {label} ID BUKAN folder")

    print(f"✅ {label} OK: {meta['name']}")
