# dep

from .._util import SomePath

from ..core      import Library, LibraryPaths
from ..core.data import Folder

from .config import AutoLibraryConfig


# auto

class AutoLibrary(Library):
    # constr

    def __init__(
            self,
            root: SomePath,
            /, *,
            # config params:
            config: AutoLibraryConfig | None = None,
            config_create_if_missing:   bool = True,
            config_allow_overwrite:     bool = False,
            # other params
            load_cache: bool = True
    ) -> None:
        super().__init__(
            root,
            load_cache=False,
            _config_skip_init=True
        )

        self._folders: dict[str, Folder] = {}
        self._paths = LibraryPaths.resolve(root)

        self._config = AutoLibraryConfig.read_write(
            self._paths.config_json,
            config_provided = config,
            # kwargs
            config_create_if_missing = config_create_if_missing,
            config_allow_overwrite   = config_allow_overwrite
        )
        self._activate()

        if load_cache:
            self.load_cache()