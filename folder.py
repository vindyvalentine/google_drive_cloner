from retry import retry
import config

class FolderManager:
    def __init__(self, drive, dst_root):
        self.drive = drive
        self.dst_root = dst_root
        self.cache = {}

    def ensure(self, path):
        parts = path.strip("/").split("/")[:-1]
        parent = self.dst_root
        cur = ""

        for p in parts:
            cur += "/" + p
            if cur in self.cache:
                parent = self.cache[cur]
                continue

            r = retry(lambda: self.drive.files().list(
                q=f"name='{p}' and mimeType='{config.FOLDER_MIME}' and '{parent}' in parents",
                fields="files(id)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
                pageSize=1
            ).execute())

            if r["files"]:
                fid = r["files"][0]["id"]
            else:
                if config.DRY_RUN:
                    print(f"[DRY] CREATE FOLDER {cur}")
                    fid = f"DRY_{cur}"
                else:
                    fid = retry(lambda: self.drive.files().create(
                        body={
                            "name": p,
                            "mimeType": config.FOLDER_MIME,
                            "parents": [parent]
                        },
                        fields="id",
                        supportsAllDrives=True
                    ).execute())["id"]

            self.cache[cur] = fid
            parent = fid

        return parent
