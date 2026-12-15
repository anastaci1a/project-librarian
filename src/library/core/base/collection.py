# dep

import os

from attrs     import evolve
from functools import cached_property
from pathlib   import Path
from types     import MappingProxyType
from typing    import ClassVar, Mapping

from ..._util import FileSystem, JSONFile, SomePath, WithActiveState, requires_active

from ..data  import Folder, Meta, Tags

from .config import CollectionConfig, CollectionPaths, CollectionSchema


# collection

class FolderCollection(WithActiveState):
    # const

    _UNCACHE_ON_UPDATE: ClassVar[tuple[str, ...]] = (
        "_tag_category_map",
        "folder_relpaths",
        "folders"
    )

    # noinspection PyPep8Naming
    @property
    def _META_GET_REFRESHED(self, /):
        def get_refreshed(meta: Meta, path: Path, /):
            return self._meta_get_refreshed(
                meta, path
            )
        return get_refreshed

    # constr

    def __init__(
            self, root: SomePath, /, *,
            # config params:
            config: CollectionConfig | None = None,
            config_create_if_missing:  bool = True,
            # etc param(s):
            load_cache: bool = True,
            # sys:
            _config_skip_init: bool = False
    ) -> None:
        self._folders: dict[str, Folder] = {}
        self._paths = CollectionPaths.resolve(root, schema=CollectionSchema())

        if not _config_skip_init:
            self._config = CollectionConfig.read_write(
                self._paths.config_json,
                config_provided = config,
                # kwargs
                config_create_if_missing = config_create_if_missing,
                config_allow_overwrite   = True # safe, always writes preferred config (provided>found>cls)
            )
            self._activate()

        if load_cache:
            self.load_cache()

    # props

    @property
    def tags(self, /) -> Tags:
        return self._config.tags_all

    @cached_property
    def _tag_to_category(self, /) -> Mapping[str, str]:
        return self._config.tags_all.get_tag_to_category()

    @cached_property
    def folders(self, /) -> Mapping[str, Folder]:
        return MappingProxyType({
            uuid: folder
            for uuid, folder in self._folders.items()
        })

    # computed props

    @cached_property
    def folder_relpaths(self, /) -> list[Path]:
        return sorted([
            Path(f"./{f.name}") for f in self._folders.values()
        ])

    # scanning

    @requires_active
    def meta_refresh(self, /) -> None:
        for f in self._folders.values():
            # noinspection PyProtectedMember
            f._meta_refresh(get_refreshed=self._META_GET_REFRESHED)
            self._write_meta(f.meta, f.path_meta)
        self._recache(write_cache_json=False) # tags are not in */cache.json

    @requires_active
    def rescan(
            self, /, *,
            # params:
            skip_if_incompatible:  bool = False,
            skip_if_missing:       bool = False,
            create_if_missing:     bool = True,
            ignore_unknown_fields: bool = True,
            fill_missing_fields:   bool = True,
            # sys:
            _recache: bool = True
    ) -> None:
        self.folders_detach_all(_recache=False)

        folder_names = [
            d.name for d in os.scandir(self._paths.root)
            if d.is_dir() and not d.name.startswith(".") # only non-dotfile dirs
        ]

        self.folders_load(
            *folder_names,

            skip_if_incompatible=skip_if_incompatible,
            skip_if_missing=skip_if_missing,
            create_if_missing=create_if_missing,
            ignore_unknown_fields=ignore_unknown_fields,
            fill_missing_fields=fill_missing_fields,
            _recache=_recache
        )

    @requires_active
    def load_cache(
            self, /, *,
            # param(s):
            skip_if_missing: bool = True
    ) -> None:
        if not self._paths.cached_json.is_file():
            return

        folder_names = JSONFile.read(self._paths.cached_json)
        if not isinstance(folder_names, list) or not all(isinstance(name, str) for name in folder_names):
            raise TypeError("Expected a JSON array of folder names in the cache.")
        self.folders_load(
            *folder_names,

            skip_if_missing=skip_if_missing,
            create_if_missing=False, # don't try to recreate removed/renamed/etc dirs
            _recache=False
        )

        self._recache(write_cache_json=False)
        # (cached list unchanged except for missing folders, to (mostly) no effect)

    # destructive ops

    @requires_active
    def purge_entire(
            self, /, *,
            # param(s):
            ignore_file_not_found: bool = True
    ) -> None:
        self.folders_purge_all(
            ignore_file_not_found=ignore_file_not_found,
            _recache=False
        )
        FileSystem.remove_data_file(self._paths.root, self._paths.config_json, ignore_not_found=ignore_file_not_found)
        FileSystem.remove_data_file(self._paths.root, self._paths.cached_json, ignore_not_found=ignore_file_not_found)
        self._deactivate()

    @requires_active
    def folders_purge_all(
            self, /, *,
            # param(s):
            ignore_file_not_found: bool = True,
            # sys:
            _recache: bool = True
    ) -> None:
        self.folders_purge(
            *self._folders.keys(),
            ignore_file_not_found=ignore_file_not_found,
            _recache=_recache
        )

    @requires_active
    def folders_detach_all(
            self, /, *,
            # sys:
            _recache: bool = True
    ) -> None:
        self.folders_detach(
            *self._folders.keys(),
            _recache=_recache
        )

    @requires_active
    def folders_purge(
            self, /, *folders_or_uuids: Folder | str,
            # params:
            ignore_not_in_collection: bool = True,
            ignore_file_not_found:    bool = True,
            # sys:
            _recache: bool = True
    ) -> None:
        for folders_or_uuid in folders_or_uuids:
            try:
                f = self._folder_get(folders_or_uuid)
                f.data_delete(ignore_not_found=ignore_file_not_found)
                self._folders.pop(f.uuid)
            except KeyError:
                if _recache: self._recache()
                if not ignore_not_in_collection:
                    raise
        if _recache: self._recache()

    @requires_active
    def folders_detach(
            self, /, *folders_or_uuids: Folder | str,
            # param(s):
            ignore_not_in_collection: bool = True,
            # sys:
            _recache: bool = True
    ) -> None:
        for folders_or_uuid in folders_or_uuids:
            try:
                f = self._folder_get(folders_or_uuid)
                f._deactivate()
                self._folders.pop(f.uuid)
            except KeyError:
                if _recache: self._recache()
                if not ignore_not_in_collection:
                    raise
        if _recache: self._recache()

    # folder ops

    @requires_active
    def folders_load(
            self, /, *folder_names: str,
            # params:
            skip_if_incompatible:  bool = False,
            skip_if_missing:       bool = False,
            create_if_missing:     bool = True,
            fill_missing_fields:   bool = False,
            ignore_unknown_fields: bool = True,
            # sys:
            _add_internal: bool = True,
            _recache:      bool = True
    ) -> set[Folder]:
        succeeded: set[Folder] = set()
        try:
            for name in set(folder_names):
                folder = self._folder_load(
                    name,
                    skip_if_incompatible=skip_if_incompatible,
                    skip_if_missing=skip_if_missing,
                    create_if_missing=create_if_missing,
                    fill_missing_fields=fill_missing_fields,
                    ignore_unknown_fields=ignore_unknown_fields,
                    _add_internal=False, # at the end, add all folders
                    _recache=False       # and recache only once
                )
                if folder is not None:
                    succeeded.add(folder)
        finally:
            if _add_internal:
                self._folders_add_internal(*succeeded, _recache=_recache)
        return succeeded

    @requires_active
    def folders_create(
            self, /, *metas: Meta | None,
            # params:
            skip_collisions:   bool = False, # overrides all other collision handling
            rename_collisions: bool = True,
            allow_overwrite:   bool = True,  # does nothing when rename_collisions is also True
            refresh_meta:      bool = False,
            # sys:
            _add_internal: bool = True,
            _recache:      bool = True
    ) -> set[Folder]:
        succeeded: set[Folder] = set()
        try:
            for meta in metas:
                folder = self._folder_create(
                    meta,
                    skip_collisions=skip_collisions,
                    rename_collisions=rename_collisions,
                    allow_overwrite=allow_overwrite,
                    refresh_meta=refresh_meta,
                    _add_internal=False, # at the end, add all folders
                    _recache=False       # and recache only once
                )
                if folder is not None:
                    succeeded.add(folder)
        finally:
            if _add_internal:
                self._folders_add_internal(*succeeded, _recache=_recache)
        return succeeded

    # system folder ops

    def _folders_add_internal(
            self, /, *folders: Folder,
            # sys:
            _recache: bool = True
    ) -> None:
        uuids = [folder.uuid for folder in folders]

        if len(uuids) != len(set(uuids)):
            raise ValueError("Duplicate UUIDs in folders being added.")

        collisions = self._folders.keys() & set(uuids)
        if collisions:
            raise ValueError(f"Folder UUIDs already loaded: {collisions!r}")

        self._folders.update(zip(uuids, folders))

        if _recache:
            self._recache()

    def _folders_remove_internal(
            self, /, *folders: Folder,
            # sys:
            _recache: bool = True
    ) -> None:
        uuids = {folder.uuid for folder in folders}

        invalid = uuids - self._folders.keys()
        if len(invalid) > 0:
            raise ValueError(f"The following UUIDs of folders to remove could not be found: {invalid!r}")

        for uuid in uuids:
            # noinspection PyProtectedMember
            self._folders.pop(uuid)._deactivate()
        if _recache: self._recache()

    def _folder_load(
            self, folder_name: str, /, *,
            # params:
            skip_if_incompatible:  bool,
            skip_if_missing:       bool,
            create_if_missing:     bool,
            ignore_unknown_fields: bool,
            fill_missing_fields:   bool,
            # sys:
            _add_internal: bool = True,
            _recache:      bool = True
    ) -> Folder | None:
        # init config
        path_folder = self._paths.folder_root(folder_name)
        path_meta   = self._paths.folder_config_json(path_folder)

        if path_meta.is_file():
            # meta exists
            meta_raw = JSONFile.read(path_meta)
            try:
                meta = Meta.deserialize(
                    meta_raw,
                    ignore_unknown_fields=ignore_unknown_fields,
                    repair_with_defaults=fill_missing_fields,
                    tag_category_fallback=self._config.tags_category_default,
                    tag_to_category=self._tag_to_category
                )
            except TypeError:
                if skip_if_incompatible:
                    return None
                raise
            meta_changed = fill_missing_fields

            # fix potential folder/meta name mismatch
            if meta.name != folder_name:
                meta = evolve(meta, name=folder_name)
                meta_changed = True

            if meta.uuid in self._folders:
                raise ValueError(f"Folder UUID already loaded: {meta.uuid!r}")

            # overwrite meta if changed internally
            if meta_changed:
                self._write_meta(meta, path_meta)

            # init loaded folder
            folder = Folder(meta, path_folder, path_meta)
        else:
            # meta does not exist
            if skip_if_missing: return None
            if not create_if_missing:
                raise FileNotFoundError(
                    f"Attempted to load the folder "
                    f"{folder_name!r} which has no metadata, "
                    f"but skip_if_missing and create_if_missing were disabled."
                )

            # init new folder
            return self._folder_create(
                Meta(name=folder_name),

                # since no meta exists, renaming is not necessary, and overwrite/refreshing is ok
                skip_collisions=False,
                rename_collisions=False,
                allow_overwrite=True,
                refresh_meta=True,

                _add_internal=False,
                _recache=_recache,
            )

        if _add_internal:
            self._folders_add_internal(
                folder, _recache=False
            )
        if _recache:
            self._recache()

        return folder

    def _folder_create(
            self, meta: Meta | None, /, *,
            # params:
            skip_collisions:   bool,
            rename_collisions: bool,
            allow_overwrite:   bool,
            refresh_meta:      bool,
            # sys:
            _add_internal: bool = True,
            _recache:      bool = True
    ) -> Folder | None:
        # init config
        meta_not_provided = meta is None
        meta = meta or Meta()
        path_folder = self._paths.folder_root(meta.name)

        # handle collisions
        if path_folder.is_dir():
            if skip_collisions:
                return None
            if rename_collisions:
                # e.g. "Untitled (3)"
                name_valid = FileSystem.make_valid_subdir_name(
                    self._paths.root, meta.name,
                    numbering_scheme=self._config.collision_resolution_template
                )
                meta = evolve(meta, name=name_valid)
                path_folder = self._paths.folder_root(meta.name)
            elif not allow_overwrite:
                raise FileExistsError(
                    f"Attempted to create the folder "
                    f"{meta.name!r} which already exists, "
                    f"but rename_collisions and allow_overwrite were disabled."
                )

        path_meta = self._paths.folder_config_json(path_folder)

        # verify meta nonexistence
        if path_meta.is_file():
            if not allow_overwrite:
                raise FileExistsError(
                    f"Attempted to create the folder "
                    f"{meta.name!r} which already has metadata, "
                    f"but allow_overwrite was disabled."
                )

        if meta.uuid in self._folders:
            raise ValueError(f"Folder UUID already loaded: {meta.uuid!r}")

        # init/refresh/add folder to internal list

        FileSystem.resolve_parents(path_meta)
        folder = Folder(meta, path_folder, path_meta)

        if refresh_meta or meta_not_provided:
            # noinspection PyProtectedMember
            folder._meta_refresh(get_refreshed=self._META_GET_REFRESHED)
        self._write_meta(folder.meta, folder.path_meta)

        if _add_internal:
            self._folders_add_internal(
                folder, _recache=False
            )
        if _recache:
            self._recache()

        return folder

    def _folder_get(self, folder_or_uuid: Folder | str, /) -> Folder:
        if isinstance(folder_or_uuid, Folder):
            folder_or_uuid = folder_or_uuid.uuid
        if isinstance(folder_or_uuid, str):
            f = self._folders.get(folder_or_uuid)
            if f is not None:
                return f
        else:
            # included for safety; accepts unchecked user input
            raise TypeError( # pyright: ignore
                f"{type(self).__name__} cannot accept "
                f"{type(folder_or_uuid)}: {folder_or_uuid!r} for folder lookup, "
                f"expected type {str.__name__} or {Folder.__name__}."
            )
        raise KeyError(
            f"{type(self).__name__} cannot accept "
            f"the provided {type(folder_or_uuid)}: {folder_or_uuid!r} for folder lookup, "
            f"it is not present in this collection."
        )

    # serial util

    # noinspection PyMethodMayBeStatic
    def _meta_get_refreshed(self, meta: Meta, path: Path, /) -> Meta:
        return meta.get_refreshed(path)

    def _write_meta(self, meta: Meta, path: Path, /) -> None:
        JSONFile.write(
            path, meta.serialize(
                tag_to_category=self._tag_to_category
            )
        )

    def _write_config(self, /) -> None:
        JSONFile.write(
            self._paths.config_json,
            self._config.serialize()
        )

    def _write_cache(self, /) -> None:
        path_strs = [str(p) for p in self.folder_relpaths]
        JSONFile.write(
            self._paths.cached_json,
            path_strs
        )

    # mgmt util

    def _rebuild_tags(
            self, /, *,
            # params:
            remove_stale:      bool = False,
            write_config_json: bool = True
    ) -> None:
        tags_existing = {} if remove_stale else self._config.tags_all
        self._config.tags_all = Tags.combine(
            tags_existing, *[
                f.meta.tags for f in self._folders.values()
            ]
        )
        if write_config_json:
            JSONFile.write(
                self._paths.config_json,
                self._config.serialize()
            )

    def _recache(
            self, /, *,
            # params:
            write_config_json: bool = True,
            write_cache_json:  bool = True
    ) -> None:
        for d in self._UNCACHE_ON_UPDATE:
            self.__dict__.pop(d, None) # pyright: ignore [reportAttributeAccessIssue]
        self._rebuild_tags(write_config_json=write_config_json)
        if write_cache_json:
            self._write_cache()
