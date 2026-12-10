# dep

from pathlib import Path
from typing  import Callable, override

from ..._util import JSONFile, FileSystem, WithActiveState, requires_active

from .meta import Meta


# folder

class Folder(WithActiveState):
    # constr

    def __init__(self, meta: Meta, path_root: Path, path_meta: Path, /):
        self._meta:      Meta = meta
        self._path_root: Path = path_root
        self._path_meta: Path = path_meta
        self._activate()

    # prop

    @property
    def meta(self, /):
        return self._meta

    @property
    def uuid(self, /):
        return self.meta.uuid

    @property
    def name(self, /):
        return self.meta.name

    @property
    def path_root(self, /):
        return self._path_root

    @property
    def path_meta(self, /):
        return self._path_meta

    # sys

    @property
    def __key(self, /) -> tuple:
        return self.is_active, self.uuid, self.name, self.path_root, self.path_meta

    @override
    def __hash__(self, /) -> int:
        return hash(self.__key)

    @override
    def __eq__(self, other: object, /) -> bool:
        if isinstance(other, Folder):
            return self.__key == other.__key
        return NotImplemented

    # meta

    @requires_active
    def meta_write(self, /) -> None:
        JSONFile.write(self.path_meta, self.meta.serialize())

    @requires_active
    def _meta_reset(
            self, get_reset: Callable[[Meta], Meta] = Meta.get_reset,
            /, *,
            # param(s):
            write_new: bool = True
    ) -> None:
        self._meta = get_reset(self._meta)
        if write_new:
            self.meta_write()

    @requires_active
    def _meta_refresh(
            self, get_refreshed: Callable[[Meta, Path], Meta] = Meta.get_refreshed,
            /, *,
            # param(s):
            write_new: bool = True
    ) -> None:
        self._meta = get_refreshed(self._meta, self.path_root)
        if write_new:
            self.meta_write()

    # data

    @requires_active
    def data_delete(self, /, *, ignore_not_found: bool = True) -> None:
        FileSystem.remove_data_file(
            self.path_root, self.path_meta,
            ignore_not_found=ignore_not_found
        )
        self._deactivate()
