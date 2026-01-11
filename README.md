## Google Drive Cloner — Folder Mirror Utility


Google Drive Cloner is a utility to synchronize (mirror) the contents of a Google Drive folder from `SRC` to `DST` in an exact, rsync-like style.

All operations are performed using the Google Drive API directly on the server side, without downloading and re-uploading files. This means the process does not depend on your local bandwidth or file size limits, and is efficient even for very large folders.

This README explains setup, usage, main features, and configuration options.

## Requirements
- Python 3.11
- Access to the Google Drive API with OAuth2 (`credentials.json` from Google Cloud Console)
- All dependencies are managed via [uv](https://github.com/astral-sh/uv) and listed in `pyproject.toml`.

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

4. Place your `credentials.json` (OAuth client) in the root of the repository. On first run, the program will create `token.json` after browser authorization.

## Running
Run the main script:

```powershell
uv run python main.py
```

The program will interactively prompt for:
- SRC Folder ID: the source folder ID (see the end of the URL `/folders/<FOLDER_ID>`)
- DST Folder ID: the destination folder ID
- Mirror mode confirmation

### The `--config` Option

You can use the `--config <file>` option to specify a custom configuration file (e.g., `--config configurations_test.json`).
If not provided, the program will use `configurations.json` by default. This configuration file contains settings such as folder lists, mappings, and other customizable parameters.

## Key Features
- **Mandatory dry-run:** All operations (create/copy/delete) are simulated first. During dry-run, output will show a `[DRY]` tag for actions not actually performed.
- **Snapshot:** Folder mapping results are saved in the `snapshots/` directory as timestamped summary files. If a snapshot is available, the program will ask whether to use it or perform a rescan.
- **State:** Synchronization status is saved in `states/` as a file unique to the SRC/DST snapshot pair. The state becomes invalid if either snapshot changes.
- **Safe delete limit:** There is a maximum number of files that can be deleted in a single execution — see `config.MAX_DELETE` in `config.py`.

## Important File Locations
- Snapshots: `snapshots/` (`snapshot_<sanitized_folder_id>_<ts>_<snapid>.json`)
- State: `states/` (`state_<md5_of_snapshot_pair>.json`)
- Global configuration: `config.py`

## Tips & Technical Notes
- To get a Folder ID: open the folder in Google Drive and copy the part after `/folders/` in the URL.
- To force a snapshot rescan, choose `no` when asked to use a cached snapshot.
- Be mindful of Google Drive API quotas/rate limits — use the retry/backoff logic in the code.

## Troubleshooting
- Authorization error: ensure `credentials.json` is correct and the account has access to the SRC/DST folders.
- Too many deletes: if the number of deletes > `config.MAX_DELETE`, the program will stop for safety.

## Contributing
Pull requests and issues are welcome. If adding major features (e.g., parallelization), please include tests or a smoke-run and check effects on state files.

## License
Use as you wish (no specific license included in this repository).

---
Summary: Place `credentials.json` in the root, run `main.py` using uv, always review the dry-run, then decide whether to apply real changes after reviewing the output.