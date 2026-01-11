

from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple, TypeAlias
MapType: TypeAlias = Dict[Tuple[str, str, str], 'MapEntry']

@dataclass
class Task:
    type: str
    id: str
    path: str
    path_id: str
    name: Optional[str] = None
    checksum: Optional[str] = None
    mimeType: Optional[str] = None
    executed: bool = False

@dataclass
class State:
    tasks: List[Task] = field(default_factory=list)

@dataclass
class Snap:
    snapshot_id: str
    files: MapType
    generated: Optional[float] = None

@dataclass
class MapEntry:
    id: str
    path: str
    path_id: str
    name: Optional[str] = None
    checksum: Optional[str] = None
    mimeType: Optional[str] = None
    md5Checksum: Optional[str] = None
    md5Folder: Optional[str] = None
