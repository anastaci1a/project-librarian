# dep

from __future__ import annotations

import os

from attrs       import field, frozen
from dataclasses import dataclass
from pathlib     import Path

from ._util      import SomePath
from ._util.data import Config


# library const

class LibraryConst:
    LIBRARY_CONFIG_DIR  = ".library"
    LIBRARY_CONFIG_FILE = "config.json"
    LIBRARY_CACHE_FILE  = "cached.json"
    FOLDER_CONFIG_DIR   = LIBRARY_CONFIG_DIR
    FOLDER_META_FILE    = "meta.json"


# library config

@frozen(kw_only=True)
class LibraryConfig(Config):
    folder_uid_len: int = field(default=16, eq=False)


# paths

def _child_path(root: Path, relative: SomePath) -> Path:
    part = Path(relative)
    reserved = os.name == "nt" and any(os.path.isreserved(p) for p in part.parts)
    if not part.parts or part.anchor or ".." in part.parts or reserved:
        raise ValueError(f"Expected a relative path inside {root}: {part}")
    path = root / part
    if root.resolve() not in path.resolve().parents:
        raise ValueError(f"Path leaves {root}: {part}")
    return path

@dataclass(frozen=True)
class LibraryPaths:
    root: Path

    # factory

    @classmethod
    def resolve(cls, library_root: SomePath) -> LibraryPaths:
        paths = LibraryPaths(Path(library_root))
        if paths.config_json.resolve() == paths.cached_json.resolve():
            raise ValueError("Library configuration and cache must use separate files")
        return paths

    # prop/util

    @property
    def config_json(self) -> Path:
        return _child_path(
            self.root,
            Path(LibraryConst.LIBRARY_CONFIG_DIR, LibraryConst.LIBRARY_CONFIG_FILE)
        )

    @property
    def cached_json(self) -> Path:
        return _child_path(
            self.root,
            Path(LibraryConst.LIBRARY_CONFIG_DIR, LibraryConst.LIBRARY_CACHE_FILE)
        )

    def folder_root(self, name: str) -> Path:
        if Path(name).name != name:
            raise ValueError(f"Expected a single folder name: {name!r}")
        return _child_path(self.root, name)

    def folder_meta_json(self, folder_root: SomePath) -> Path:
        return _child_path(
            Path(folder_root),
            Path(LibraryConst.FOLDER_CONFIG_DIR, LibraryConst.FOLDER_META_FILE)
        )
