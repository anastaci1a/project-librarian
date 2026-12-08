# dep

from attrs   import Factory, define, field, frozen
from pathlib import Path
from typing  import Self

from .._util.data.serial import SerializableModel
from .._util.data        import Config
from .._util             import FileSystem, SomePath

from .data import Tags


# schema

@frozen(kw_only=True)
class LibrarySchema(SerializableModel):
    lib_config_dir:    str = ".library"
    lib_config_file:   str = "config.json"
    lib_meta_file:     str = "meta.json"
    lib_cache_file:    str = "cached.json"
    folder_config_dir: str = field(default=Factory(lambda self : self.lib_config_dir, takes_self=True))
    folder_meta_file:  str = field(default=Factory(lambda self : self.lib_meta_file,  takes_self=True))


# config

@define
class LibraryConfig(Config):
    tags_all:              Tags = Tags(())
    tags_category_default: str  = "_"


# paths

@frozen(kw_only=True)
class LibraryPaths:
    root:   Path          = field(converter=Path)
    schema: LibrarySchema = LibrarySchema()

    # factory

    @classmethod
    def resolve(
            cls, root: SomePath, /, *,
            # param(s):
            schema: LibrarySchema = LibrarySchema()
    ) -> Self:
        paths = cls(root=root, schema=schema)
        if paths.config_json.resolve() == paths.cached_json.resolve():
            raise ValueError("Library configuration and cache must use separate files")
        return paths

    # prop/util

    @property
    def config_json(self, /) -> Path:
        return FileSystem.get_child_path(
            self.root, self.schema.lib_config_dir, self.schema.lib_config_file
        )

    @property
    def meta_file(self, /) -> Path:
        return FileSystem.get_child_path(
            self.root, self.schema.lib_config_dir, self.schema.lib_meta_file
        )

    @property
    def cached_json(self, /) -> Path:
        return FileSystem.get_child_path(
            self.root, self.schema.lib_config_dir, self.schema.lib_cache_file
        )

    def folder_root(self, name: str, /) -> Path:
        if Path(name).name != name:
            raise ValueError(f"Expected a single folder name: {name!r}")
        return FileSystem.get_child_path(self.root, name)

    def folder_meta_json(self, folder_root: SomePath, /) -> Path:
        return FileSystem.get_child_path(
            folder_root, self.schema.folder_config_dir, self.schema.folder_meta_file
        )
