# dep

from attrs   import define, field, frozen
from pathlib import Path
from typing  import Self

from ..._util             import FileSystem, SomePath
from ..._util.data        import Config
from ..._util.data.serial import SerializableModel

from ..data import Tags


# schema

@frozen(kw_only=True)
class CollectionSchema(SerializableModel):
    config_dir:         str = ".collection"
    config_file:        str = "config.json"
    cache_file:         str = "cached.json"
    folder_config_dir:  str = ".collection"
    folder_config_file: str = "config.json"


# config

@define(kw_only=True)
class CollectionConfig(Config):
    tags_all:                       Tags = Tags(())
    tags_category_default:          str  = "_"
    collision_resolution_template:  str  = "%s (%d)"


# paths

@frozen(kw_only=True)
class CollectionPaths[T: CollectionSchema = CollectionSchema]:
    schema: T
    root:   Path = field(converter=Path)

    # factory

    @classmethod
    def resolve(
            cls, root: SomePath, /, *,
            # param(s):
            schema: T
    ) -> Self:
        paths = cls(root=root, schema=schema)
        if paths.config_json.resolve() == paths.cached_json.resolve():
            raise ValueError("Configuration and cache must be separate files.")
        return paths

    # prop/util

    @property
    def config_dir(self, /) -> Path:
        return FileSystem.get_child_path(
            self.root, self.schema.config_dir
        )

    @property
    def config_json(self, /) -> Path:
        return FileSystem.get_child_path(
            self.root, self.schema.config_dir, self.schema.config_file
        )

    @property
    def cached_json(self, /) -> Path:
        return FileSystem.get_child_path(
            self.root, self.schema.config_dir, self.schema.cache_file
        )

    def folder_root(self, name: str, /) -> Path:
        if Path(name).name != name:
            raise ValueError(f"Expected a single folder name: {name!r}")
        return FileSystem.get_child_path(self.root, name)

    def folder_config_json(self, folder_root: SomePath, /) -> Path:
        return FileSystem.get_child_path(
            folder_root, self.schema.folder_config_dir, self.schema.folder_config_file
        )
