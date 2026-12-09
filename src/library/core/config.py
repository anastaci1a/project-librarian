# dep

from attrs import frozen, define

from .base import CollectionConfig, CollectionPaths, CollectionSchema


# schema

@frozen(kw_only=True)
class LibrarySchema(CollectionSchema):
    config_dir:        str = ".librarian"
    folder_config_dir: str = ".librarian"


# config

@define(kw_only=True)
class LibraryConfig(CollectionConfig):
    pass


# paths

@frozen(kw_only=True)
class LibraryPaths[T: LibrarySchema = LibrarySchema](CollectionPaths[T]):
    pass
