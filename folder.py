from retry import retry
import config

class FolderManager:
    def __init__(self, drive, dst_root):
        self.drive = drive
        self.dst_root = dst_root
        self.cache = {}

    def ensure(self, path, parent_id, is_folder=False):
        print(f"Ensuring path: {path}")

        # Determine if the path is a folder path or a file path
        norm_path = path.strip("/")
        if is_folder:
            # Treat as folder path: use all parts
            parts = norm_path.split("/") if norm_path else []
        else:
            # Treat as file path: use all but last part
            parts = norm_path.split("/")[:-1] if norm_path else []

        parent = self.dst_root
        cur = ""

        for p in parts:
            cur += "/" + p
            key = f"{cur}|{parent_id}"
            if key in self.cache:
                parent = self.cache[key]
                continue

            print(f"Checking folder {p} in parent {parent}")
            r = retry(lambda: self.drive.files().list(
                q=f"name='{p}' and mimeType='{config.FOLDER_MIME}' and '{parent}' in parents",
                fields="files(id)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
                pageSize=1
            ).execute())

            create_new = False
            if r["files"]:
                fid = r["files"][0]["id"]
                if fid in self.cache.values():
                    # It is another folder with the same name
                    create_new = True
                print(f"Found existing folder {fid}")
            else:
                create_new = True

            if create_new:
                print(f"Creating folder {p}")
                fid = retry(lambda: self.drive.files().create(
                    body={
                        "name": p,
                        "mimeType": config.FOLDER_MIME,
                        "parents": [parent]
                    },
                    fields="id",
                    supportsAllDrives=True
                ).execute())["id"]

            self.cache[key] = fid
            parent = fid

        return parent
