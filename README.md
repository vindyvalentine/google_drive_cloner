## Drive Cloner — Mirror Folder Utility

Drive Cloner is a utility to synchronize (mirror) the contents of a Google Drive folder from `SRC` to `DST` in an "rsync/mirror exact" style.

This README explains setup, usage, and important behaviors (such as mandatory dry-run, snapshot, and state management).

## Requirements
- Python 3.11 (see `.python-version`)
- Access to the Google Drive API with OAuth2 (a `credentials.json` file from Google Cloud Console)
- All dependencies are managed via [uv](https://github.com/astral-sh/uv) and specified in `pyproject.toml`.

## Setup
1. Install [uv](https://github.com/astral-sh/uv) if you don't have it:

	```powershell
	pip install uv
	```

2. Create and activate a virtual environment (PowerShell):

	```powershell
	uv venv
	.\.venv\Scripts\Activate.ps1
	```

3. Install all dependencies:

	```powershell
	uv pip install -r pyproject.toml
	```

4. Add your `credentials.json` (OAuth client) to the root of the repository. On first run, the program will create `token.json` after browser authorization.

## Running
Run the main script:

```powershell
uv pip run python .\main.py
```

The program will interactively prompt for:
- SRC Folder ID: the source folder ID (see the end of the URL `/folders/<FOLDER_ID>`)
- DST Folder ID: the destination folder ID
- Mirror mode confirmation

Note: The program always performs a DRY-RUN first (simulation). After the dry-run, you will be asked whether to apply the actual changes.

## Key Features
- **Mandatory dry-run:** All operations (create/copy/delete) are simulated first. During dry-run, output will show a `[DRY]` tag for actions not actually performed.
- **Snapshot:** Folder mapping results are saved in the `snapshots/` directory as timestamped summary files. If a snapshot is available, the program will ask whether to use it or perform a rescan.
- **State:** Synchronization status is saved in `states/` as a file unique to the SRC/DST snapshot pair. The state becomes invalid if either snapshot changes.
- **Safe delete limit:** There is a maximum number of files that can be deleted in a single execution — see `config.MAX_DELETE` for configuration.

## Important File Locations
- Snapshots: `snapshots/` (files named `snapshot_<sanitized_folder_id>_<ts>_<snapid>.json`)
- State: `states/` (files named `state_<md5_of_snapshot_pair>.json`)
- Global configuration: `config.py`

## Tips & Technical Notes
- To get a Folder ID: open the folder in Google Drive, and look for the part after `/folders/` in the URL.
- To force a snapshot rescan, choose `no` when asked to use a cached snapshot.
- On Windows, for parallelization (to speed up scanning/transfer), use threads (`ThreadPoolExecutor`) and create a Drive service per thread (thread-local) to avoid fork issues.
- Be mindful of Google Drive API quotas/rate limits — use the retry/backoff logic in the code.

## Troubleshooting
- Authorization error: ensure `credentials.json` is correct and the account has access to the SRC/DST folders.
- Missing or expired token: delete `token.json` and rerun to trigger re-authorization.
- Too many deletes: if the number of deletes > `config.MAX_DELETE`, the program will stop for safety.

## Contributing
Pull requests and issues are welcome. If adding major features (e.g., parallelization), please include tests or a smoke-run and check effects on state files.

## License
Use as you wish (no specific license included in this repository).

---
Summary: Place `credentials.json` in the root, run `main.py` using uv, always review the dry-run, then decide whether to apply real changes after reviewing the output.