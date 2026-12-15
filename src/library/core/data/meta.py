# dep

from attrs   import Factory, evolve, field, frozen
from pathlib import Path
from typing  import Callable, ClassVar, Mapping, Self, override

from ..._util             import FileSystem, Generator
from ..._util.data        import SerializableDateTime, SerializablePath
from ..._util.file        import JSONValue, SomePath

from .tags import SerializableModelWithSimpleTags, SimpleTags, Tag, Tags


# meta util

def _optional_path(value: SomePath | SerializablePath | None, /) -> SerializablePath | None:
    return None if value is None else SerializablePath(value)


# meta

@frozen(kw_only=True)
class Meta(SerializableModelWithSimpleTags):
    omit_none: ClassVar[bool] = True

    # props

    uuid: str        = field(factory=Generator.uuid)
    name: str        = "Untitled"
    tags: SimpleTags = field(default=SimpleTags([]), converter=SimpleTags)

    date_created: SerializableDateTime = field(
        factory=SerializableDateTime.now,
        converter=SerializableDateTime
    )
    date_modified: SerializableDateTime = field(
        default=Factory(lambda self : self.date_created, takes_self=True),
        converter=SerializableDateTime,
    )

    description: str              | None = None
    path_icon:   SerializablePath | None = field(default=None, converter=_optional_path)

    # serial impl

    @override
    def serialize(
            self, /, *,
            # param(s):
            tag_to_category: Mapping[str, str] | Tags | None = None
    ) -> dict[str, JSONValue]:
        return self._serialize(tag_to_category=tag_to_category)

    @override
    @classmethod
    def deserialize(
            cls, serialized: JSONValue, /, *,
            # params:
            ignore_unknown_fields: bool              = True,
            repair_with_defaults:  bool              = False,
            uuid_generator:        Callable[[], str] = Generator.uuid,
            tag_category_fallback: str               = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Tags | None = None
    ) -> Self:
        values = cls._decode_fields(
            serialized,
            ignore_unknown_fields=ignore_unknown_fields,
            skip_none=repair_with_defaults,
            tag_category_fallback=tag_category_fallback,
            tag_to_category=tag_to_category
        )

        # ext options
        if repair_with_defaults:
            if "uuid" not in values:
                values["uuid"] = uuid_generator()
        else:
            missing = {"uuid", "name", "tags", "date_created", "date_modified"} - values.keys()
            if missing:
                raise TypeError(f"Missing required metadata fields: {missing}")

        return cls(**values)

    # meta util

    def get_reset(self, /) -> Self:
        return type(self)(uuid=self.uuid, name=self.name)

    def get_refreshed(self, root: Path, /) -> Self:
        children = FileSystem.get_children(
            root,
            sublevels=5,
            include_root=False,
            exclude_dotfiles=True,
            exclude_folders=True
        )

        date_modified = (
            FileSystem.get_latest_date_modified(children)
            or FileSystem.get_date_modified(root)
        )

        earliest = FileSystem.get_earliest_date_modified(children) or date_modified
        previous = self.date_created.data
        if previous.tzinfo is not None:
            date_modified = date_modified.astimezone(previous.tzinfo)
            earliest = earliest.astimezone(previous.tzinfo)
        date_created = min(date_modified, earliest, previous)

        # noinspection PyTypeChecker
        return evolve(self, date_created=date_created, date_modified=date_modified)
