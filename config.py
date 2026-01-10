DRY_RUN = False
MAX_DELETE = 500
RETRY_MAX = 6

STATE_FILE = "sync_state.json"
SRC_SNAPSHOT = "src_snapshot.json"
DST_SNAPSHOT = "dst_snapshot.json"

# Directory to hold per-folder snapshots. Files will be named like
# snapshots/src_snapshot_<folder_id>.json
SNAPSHOT_DIR = "snapshots"

FOLDER_MIME = "application/vnd.google-apps.folder"
