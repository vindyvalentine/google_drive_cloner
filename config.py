"""Configuration defaults and optional JSON-backed overrides.

This module loads `configurations.json` (if present) from the repository root and
overrides the default values. The JSON file can contain keys such as:

- DRY_RUN (bool)
- SRC_ROOT (string)  -- optional default source folder id
- DST_ROOT (string)  -- optional default destination folder id
- MAX_DELETE (int)
- RETRY_MAX (int)
- SNAPSHOT_DIR (string)
- STATE_DIR (string)

If the JSON file is missing or malformed the module falls back to sane defaults.
"""

import json
import os

# Defaults
DRY_RUN = False
MAX_DELETE = 500
RETRY_MAX = 6

# legacy single-file names (still used internally by some helpers)
STATE_FILE = "sync_state.json"
SRC_SNAPSHOT = "src_snapshot.json"
DST_SNAPSHOT = "dst_snapshot.json"

# directories for snapshots and states
SNAPSHOT_DIR = "snapshots"
STATE_DIR = "states"

FOLDER_MIME = "application/vnd.google-apps.folder"

# Optional runtime-config file (JSON)
_CONFIG_JSON = "configurations.json"

def _load_overrides():
	path = os.path.join(os.getcwd(), _CONFIG_JSON)
	if not os.path.exists(path):
		return {}
	try:
		with open(path, "r", encoding="utf-8") as f:
			data = json.load(f)
			if not isinstance(data, dict):
				return {}
			return data
	except Exception:
		# ignore invalid JSON and keep defaults
		return {}


# Apply overrides from JSON if available
_OVERRIDES = _load_overrides()

DRY_RUN = bool(_OVERRIDES.get("DRY_RUN", DRY_RUN))
MAX_DELETE = int(_OVERRIDES.get("MAX_DELETE", MAX_DELETE))
RETRY_MAX = int(_OVERRIDES.get("RETRY_MAX", RETRY_MAX))

SNAPSHOT_DIR = str(_OVERRIDES.get("SNAPSHOT_DIR", SNAPSHOT_DIR))
STATE_DIR = str(_OVERRIDES.get("STATE_DIR", STATE_DIR))

# Optional default folder ids
SRC_ROOT = _OVERRIDES.get("SRC_ROOT")
DST_ROOT = _OVERRIDES.get("DST_ROOT")

def reload_from_file():
	"""Reload overrides from `configurations.json` at runtime.

	Call this if you expect `configurations.json` to change while the program
	is running and want to pick up new values.
	"""
	global _OVERRIDES, DRY_RUN, MAX_DELETE, RETRY_MAX, SNAPSHOT_DIR, STATE_DIR, SRC_ROOT, DST_ROOT
	_OVERRIDES = _load_overrides()
	DRY_RUN = bool(_OVERRIDES.get("DRY_RUN", DRY_RUN))
	MAX_DELETE = int(_OVERRIDES.get("MAX_DELETE", MAX_DELETE))
	RETRY_MAX = int(_OVERRIDES.get("RETRY_MAX", RETRY_MAX))
	SNAPSHOT_DIR = str(_OVERRIDES.get("SNAPSHOT_DIR", SNAPSHOT_DIR))
	STATE_DIR = str(_OVERRIDES.get("STATE_DIR", STATE_DIR))
	SRC_ROOT = _OVERRIDES.get("SRC_ROOT")
	DST_ROOT = _OVERRIDES.get("DST_ROOT")


