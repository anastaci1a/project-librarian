# dep

import json
import os

from datetime import datetime
from pathlib  import Path
from typing   import Any

from errno import EEXIST, ENOTEMPTY


# const

type SomePath = str | os.PathLike[str]

type JSONPrimitive = None | bool | int | float | str
type JSONValue = JSONPrimitive | list[JSONValue] | dict[str, JSONValue]


# basic file/folder utils / data collection

class FileSystem:
    @staticmethod
    def remove_data_file(
            root: Path, file: Path, /, *,
            # param(s):
            ignore_not_found: bool = True
    ) -> None:
        root = root.resolve()
        parent = file.parent.resolve()
        if parent != root and root not in parent.parents:
            raise ValueError(f"File is outside {root}: {file}")
        try:
            file.unlink()
        except FileNotFoundError:
            if not ignore_not_found:
                raise
        if parent != root:
            try:
                parent.rmdir()
            except OSError as e:
                if e.errno not in (ENOTEMPTY, EEXIST):
                    raise
                elif not ignore_not_found:
                    raise

    @classmethod
    def make_valid_subdir_name(
            cls, root: SomePath, proposed_name: str, /, *,
            # param(s):
            numbering_scheme: str = "%s (%d)"
    ):
        test_name, i = proposed_name, 2
        while (Path(root) / Path(test_name)).is_dir():
            test_name = numbering_scheme % (proposed_name, i)
            i += 1
        return test_name

    @classmethod
    def resolve_parents(cls, file: SomePath, /) -> None:
        Path(file).parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_date_created(cls, file: SomePath, /) -> datetime:
        stat, ts = Path(file).stat(), None
        try:
            ts = stat.st_birthtime
        except AttributeError:
            ts = stat.st_ctime
        return datetime.fromtimestamp(ts)

    @classmethod
    def get_date_modified(cls, file: SomePath, /) -> datetime:
        return datetime.fromtimestamp(
            Path(file).stat().st_mtime
        )

    @staticmethod
    def get_earliest_date_modified(paths: list[Path], /) -> datetime | None:
        ts_earliest = min(
            (path.stat().st_mtime for path in paths),
            default=None
        )
        if ts_earliest is None:
            return None
        return datetime.fromtimestamp(ts_earliest)

    @staticmethod
    def get_latest_date_modified(paths: list[Path], /) -> datetime | None:
        ts_latest = max(
            (path.stat().st_mtime for path in paths),
            default=None
        )
        if ts_latest is None:
            return None
        return datetime.fromtimestamp(ts_latest)

    @classmethod
    def get_children(
            cls, root: SomePath, /, *,
            # params:
            sublevels:        int  = 1,
            include_root:     bool = True,
            exclude_dotfiles: bool = False,
            exclude_folders:  bool = False
    ) -> list[Path]:
        if sublevels < 0:
            raise ValueError("sublevels must be greater than or equal to 0")

        root = Path(root)
        scanned: list[Path] = []

        if sublevels > 0:
            children = [
                path for path in root.iterdir()
                if not exclude_dotfiles or not path.name.startswith(".")
            ]
            subdirs = [path for path in children if path.is_dir()]

            scanned.extend(
                path for path in children
                if not exclude_folders or not path.is_dir()
            )

            if sublevels > 1:
                for subdir in subdirs:
                    scanned.extend(cls.get_children(
                        subdir,
                        sublevels=sublevels - 1,
                        include_root=False,
                        exclude_dotfiles=exclude_dotfiles,
                        exclude_folders=exclude_folders
                    ))

        if include_root:
            scanned.append(root)
        return scanned

    @staticmethod
    def get_child_path(
            root: SomePath, /,
            *relatives: SomePath
    ) -> Path:
        root = Path(root)
        part = Path(*relatives)
        reserved = os.name == "nt" and any(os.path.isreserved(p) for p in part.parts)
        if not part.parts or part.anchor or ".." in part.parts or reserved:
            raise ValueError(f"Expected a valid relative path inside {root}: {part}")
        path = root / part
        if root.resolve() not in path.resolve().parents:
            raise ValueError(f"Path leaves {root}: {part}")
        return path

# json-specific utils

class JSONFile:
    class _ImmutEncoder(json.JSONEncoder):
        def default(self, o):
            if isinstance(o, set):
                return list(o)
            else:
                return super().default(o)

    @staticmethod
    def write(
            outfile: SomePath, json_serializable: Any, /, *,
            # params:
            create_parent_dirs:                bool = True,
            if_exists_preserve_unknown_fields: bool = False
    ) -> str:
        wr = lambda data : JSONFile._write(
            outfile, data, create_parent_dirs=create_parent_dirs
        )
        if not if_exists_preserve_unknown_fields or not Path(outfile).is_file():
            return wr(json_serializable)
        return wr(JSONFile.read(outfile) | json_serializable)


    @staticmethod
    def _write(
            outfile: SomePath, json_serializable: Any, /, *,
            # params:
            create_parent_dirs: bool = True,
            indent:             int  = 2,
            sort_keys:          bool = False,
    ) -> str:
        path = Path(outfile)
        if create_parent_dirs:
            FileSystem.resolve_parents(path)
        json_str = json.dumps(
            json_serializable,
            indent=indent,
            sort_keys=sort_keys,
            cls=JSONFile._ImmutEncoder
        )
        with open(path, "w") as file:
            file.write(json_str)
        return json_str

    @staticmethod
    def read(infile: SomePath, /) -> Any:
        with open(infile, "r") as file:
            json_str = "".join(file.readlines())
        return json.loads(json_str)
