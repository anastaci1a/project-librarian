# dep

from pathlib import Path

from .._util import SomePath

from .base   import FolderCollection
from .config import LibraryConfig, LibraryPaths, LibrarySchema
from .data   import Folder, Meta



# library

class Library(FolderCollection):
    # constr

    def __init__(
            self,
            root: SomePath,
            /, *,
            # config params:
            config:   LibraryConfig | None = None,
            config_create_if_missing: bool = True,
            config_allow_overwrite:   bool = False,
            # other params
            load_cache: bool = True
    ) -> None:
        super().__init__(
            root,
            load_cache=False,
            _config_skip_init=True
        )

        self._folders: dict[str, Folder] = {}
        self._paths = LibraryPaths.resolve(root, schema=LibrarySchema())

        self._config = LibraryConfig.read_write(
            self._paths.config_json,
            config_provided = config,
            # kwargs
            config_create_if_missing = config_create_if_missing,
            config_allow_overwrite   = config_allow_overwrite
        )
        self._activate()

        if load_cache:
            self.load_cache()

    # serial util

    # noinspection PyMethodMayBeStatic
    def _meta_get_refreshed(self, meta: Meta, path: Path, /) -> Meta:
        return super()._meta_get_refreshed(meta, path)









