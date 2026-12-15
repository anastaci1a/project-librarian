# dep

from __future__ import annotations

import re

from attrs       import frozen, field
from collections import defaultdict
from enum        import Enum
from types       import MappingProxyType
from typing      import Any, ClassVar, Collection, Iterable, Iterator, KeysView, Mapping, Self, Sequence, TypeIs, cast, final, override

from ..._util.data.serial import SerializableModel, SerializableValue
from ..._util.file        import JSONValue


# tag input typing

type Tag_Input = str | tuple[str, str]

def _is_taginput(value: Any, /) -> TypeIs[Tag_Input]:
    return (
        isinstance(value, str)
        or (
            isinstance(value, tuple)
            and len(value) == 2
            and all(
                isinstance(s, str) for s in value
            )
        )
    )


# tag primitive

class Tag(SerializableValue[str | tuple[str, str], tuple[str, str]]):
    # const

    CATEGORY_FALLBACK: ClassVar[str] = "_"

    # init

    # noinspection PyMissingConstructor
    def __init__(
            self, unparsed: Tag_Input | Self, /, *,
            # param(s):
            category_fallback: str = CATEGORY_FALLBACK
    ) -> None:
        if isinstance(unparsed, type(self)):
            parsed = unparsed._data
        else:
            parsed = self._parse(cast(str, unparsed), category_fallback=category_fallback)

        object.__setattr__(self, "_data", parsed)

    # prop

    @property
    def category(self, /) -> str:
        return self.data[0]

    @property
    def tag(self, /) -> str:
        return self.data[1]

    # serial

    @override
    @classmethod
    def _parse(
            cls, unparsed: Tag_Input, /, *,
            # param(s):
            category_fallback: str = CATEGORY_FALLBACK
    ) -> tuple[str, str]:
        if not _is_taginput(unparsed):
            raise TypeError(
                f"{cls.__name__} cannot parse "
                f"{type(unparsed).__name__}: {unparsed!r} "
                f"(non-TagInput)"
            )

        if isinstance(unparsed, str):
            split = re.split(r"(?<!\\):", unparsed)
            if len(split) > 2:
                raise ValueError(
                    f"{cls.__name__} cannot parse "
                    f"{type(unparsed).__name__}: {unparsed!r}, "
                    f">1 unescaped colons were detected."
                )

            data = tuple(cls._unescape(s) for s in split)
            if len(data) == 1:
                data = (category_fallback, data[0])
            else:
                data = (data[0], data[1])
        else:
            data = unparsed # tuple case

        invalid = [s for s in data if len(s) == 0]
        if len(invalid) > 0:
            raise ValueError(
                f"{cls.__name__} cannot parse "
                f"{type(unparsed).__name__}: {unparsed!r}, "
                f"a 0-length tag name and/or category was detected."
            )

        return super()._parse(data) # tuple case

    @override
    def serialize(self, /, *, omit_category: bool = False) -> str:
        category, tag = self._escape(self.category), self._escape(self.tag)
        if omit_category:
            return tag
        return f"{category}:{tag}"

    @override
    @classmethod
    def deserialize(
            cls, serialized: JSONValue, /, *,
            # param(s):
            category_fallback: str = CATEGORY_FALLBACK
    ) -> Self:
        if cls._is_input_type(serialized):
            return cls(serialized, category_fallback=category_fallback)
        return super().deserialize(serialized)

    # util

    @staticmethod
    def _escape(text: str, /) -> str:
        return text.replace(
            ":", "\\:"
        )

    @staticmethod
    def _unescape(text: str, /) -> str:
        return text.replace(
            "\\:", ":"
        )


# tags input/data typing

type Tags_ListInput = Iterable[Tag_Input | Tag]
type Tags_MapInput  = Mapping[str, Iterable[str]]

type Tags_Input = Tags_ListInput | Tags_MapInput
type Tags_Data  = Mapping[str, tuple[str, ...]]

type _Tags_ListInput_Shallow = Iterable[Any]
type _Tags_MapInput_Shallow  = Mapping[str, _Tags_ListInput_Shallow]
type _Tags_Input_Shallow      = _Tags_ListInput_Shallow | _Tags_MapInput_Shallow

def _is_tags_listinput_shallow(value: Any, /) -> TypeIs[_Tags_ListInput_Shallow]:
    return (
        isinstance(value, Iterable)
        and not isinstance(value, (str, bytes, Mapping))
    )

def _is_tags_mapinput_shallow(value: Any, /) -> TypeIs[_Tags_MapInput_Shallow]:
    return (
        isinstance(value, Mapping)
        and all(
            isinstance(k, str)
            and _is_tags_listinput_shallow(v)
            for k, v in value.items()
        )
    )

def _is_tagsinput_shallow(value: Any, /) -> TypeIs[_Tags_Input_Shallow]:
    return _is_tags_listinput_shallow(value) or _is_tags_mapinput_shallow(value)


# multi-tag collection

class Tags(SerializableValue[Tags_Input, Tags_Data], Collection[Tag]):
    # init

    # noinspection PyMissingConstructor
    def __init__(
            self, unparsed: Tags_Input | Tags, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Tags | None = None
    ):
        parsed = self._parse(
            unparsed,
            category_fallback=category_fallback,
            tag_to_category=tag_to_category
        )

        object.__setattr__(self, "_data", parsed)

    # prop

    @property
    def categories(self, /) -> KeysView[str]:
        return self._data.keys()

    # sys

    @override
    def __iter__(self) -> Iterator[Tag]:
        return (
            Tag((category, name))
            for category, names in self.data.items()
            for name in names
        )

    @override
    def __len__(self, /) -> int:
        return sum(len(names) for names in self._data.values())

    @override
    def __contains__(self, item: object, /) -> bool:
        if not isinstance(item, Tag):
            raise NotImplementedError()
        return item.tag in self._data.get(item.category, ())

    # serial

    @override
    @classmethod
    def _parse(
            cls, unparsed: Tags_Input | Tags, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Tags | None = None
    ) -> Tags_Data:
        if isinstance(unparsed, Tags):
            return unparsed._data

        data: dict[str, tuple[str, ...]] = {}
        if _is_tags_mapinput_shallow(unparsed):
            for category, names_unparsed in unparsed.items():
                if not _is_tags_listinput_shallow(names_unparsed):
                    raise TypeError(
                        f"{cls.__name__} cannot parse "
                        f"{type(names_unparsed).__name__}: {names_unparsed!r} "
                        f"(invalid/non-Iterable), from "
                        f"{type(unparsed).__name__}: {unparsed!r}"
                    )
                names_temp: dict[str, None] = {} # to ignore second+ tag occurrences
                for n in names_unparsed:
                    if not isinstance(n, str):
                        raise TypeError(
                            f"{cls.__name__} cannot parse "
                            f"{type(n).__name__}: {n!r} "
                            f"(non-str), from "
                            f"{type(unparsed).__name__}: {unparsed!r}"
                        )
                    names_temp[n] = None
                data[category] = tuple(names_temp)
        elif _is_tags_listinput_shallow(unparsed):
            temp_data: defaultdict[str, dict[str, None]] = defaultdict(dict) # to ignore second+ tag occurrences
            for item in unparsed:
                tag = cls._parse_tag( # handles remaining type-checking
                    item,
                    category_fallback=category_fallback,
                    tag_to_category=tag_to_category
                )
                temp_data[tag.category][tag.tag] = None
            data = {category: tuple(tags) for category, tags in temp_data.items()}
        else:
            raise TypeError(
                f"{cls.__name__} cannot parse "
                f"{type(unparsed).__name__}: {unparsed!r} "
                f"(non-TagsInput)"
            )

        return MappingProxyType(data)

    @classmethod
    def _parse_tag(
            cls, unparsed: Tag_Input | Tag, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Tags | None = None
    ) -> Tag:
        if isinstance(unparsed, Tag):
            return unparsed

        if isinstance(unparsed, str):
            tag_to_category = cls._parse_tag_to_category(tag_to_category)
            category_fallback = tag_to_category.get(unparsed, category_fallback)

        return Tag(unparsed, category_fallback=category_fallback)

    @override
    def serialize(
            self, /, *,
            # param(s):
            do_sort: bool = False
    ) -> JSONValue:
        serialize_method = (lambda v : sorted(v)) if do_sort else (lambda v : list(v))
        return cast(JSONValue, {
            k: serialize_method(v)
            for k, v in self.data.items()
        })

    @classmethod
    def deserialize(
            cls, serialized: JSONValue, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Self | None = None
    ) -> Self:
        if cls._is_input_type(serialized):
            return cls(
                serialized,
                category_fallback=category_fallback,
                tag_to_category=tag_to_category
           )

        raise TypeError(
            f"{cls.__name__} cannot parse "
            f"{type(serialized).__name__}: {serialized!r}"
        )

    # util

    @classmethod
    def combine(cls, /, *to_combine: Tags_Input | Tags) -> Self:
        combined: defaultdict[str, dict[str, None]] = defaultdict(dict)

        for item in to_combine:
            data = item.data if isinstance(item, Tags) else cls._parse(item)
            for category, names in data.items():
                for name in names:
                    combined[category][name] = None

        return cls({
            category: tuple(names)
            for category, names in combined.items()
        })

    def get_tag_to_category(
            self, /, *,
            # param(s):
            priority_ordered_list: Sequence[str] | None = None
    ) -> Mapping[str, str]:
        priority_ordered_list = priority_ordered_list or list(self.categories)

        cumul = self.get_tag_to_categories_cumul()
        prioritized: dict[str, str] = {}

        for tag in cumul.keys():
            categs = cumul[tag]
            for p in priority_ordered_list:
                if tag in prioritized: break
                if p in categs:
                    prioritized[tag] = p; break
            if tag not in prioritized:
                prioritized[tag] = list(categs)[0]

        return MappingProxyType(prioritized)

    def get_tag_to_categories_cumul(self, /) -> Mapping[str, tuple[str, ...]]:
        cumul: defaultdict[str, dict[str, None]] = defaultdict(dict)

        for category in self.data.keys():
            for tag in self.data[category]:
                cumul[tag][category] = None

        return MappingProxyType({
            tag: tuple(categories)
            for tag, categories in cumul.items()
        })

    # typing util

    @override
    @classmethod
    def _is_input_type(cls, obj: object, /) -> TypeIs[Tags_Input]:
        return (
                isinstance(obj, cls)
                or _is_tags_mapinput_shallow(obj)
                or _is_tags_listinput_shallow(obj)
        )

    # priv util

    @final
    @classmethod
    def _parse_tag_to_category(
            cls, tag_to_category: Mapping[str, str] | Tags | None, /
    ) -> Mapping[str, str]:
        if tag_to_category is None:
            return MappingProxyType({})
        if isinstance(tag_to_category, Mapping):
            return tag_to_category
        return tag_to_category.get_tag_to_category()


# simple tags (lossy, reconstructed by tag_to_category map)

class SimpleTags(Tags):
    # serial impl

    @override
    def serialize(
            self, /, *,
            # param(s):
            do_sort: bool = False,
            tag_to_category: Mapping[str, str] | Tags | None = None
    ) -> JSONValue:
        tag_to_category = self._parse_tag_to_category(tag_to_category)
        unique_tags: list[str] = list()
        for category, tags in self.data.items():
            for tag in tags:
                is_accounted = (
                        tag in tag_to_category
                        and tag_to_category[tag] == category
                )
                unique_tags.append(
                    Tag((category, tag)).serialize(
                        omit_category=is_accounted
                    )
                )
        if do_sort: unique_tags.sort()
        return unique_tags # pyright: ignore [reportReturnType]


# (when a SerializableModel needs to use SimpleTags)

class SerializableModelWithSimpleTags(SerializableModel):
    # templates impl

    @override
    @classmethod
    def _encode_value(
            cls, value: Any, /, *,
            # params:
            tag_to_category: Mapping[str, str] | Tags | None = None,
            **kwargs: Any
    ) -> JSONValue:
        if isinstance(value, SimpleTags):
            return value.serialize(tag_to_category=tag_to_category)
        return super()._encode_value(
            value, tag_to_category=tag_to_category, **kwargs
        )

    @override
    @classmethod
    def _decode_value(
            cls, hint: Any, value: JSONValue, path: str, /, *,
            # params:
            tag_category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Tags | None = None,
            **kwargs: Any
    ) -> Any:
        if isinstance(hint, type) and issubclass(hint, Tags):
            try:
                return hint.deserialize(
                    value,
                    category_fallback=tag_category_fallback,
                    tag_to_category=tag_to_category
                )
            except (TypeError, ValueError) as error:
                raise TypeError(f"{path}: {error}") from error
        return super()._decode_value(
            hint, value, path,
            tag_category_fallback=tag_category_fallback,
            tag_to_category=tag_to_category,
            **kwargs
        )


# tag map typing

type TagMap_MapInput = Mapping[str, Tags_Input]
type TagMap_MapData  = Mapping[str, SimpleTags]

type _TagMap_MapInput_Shallow = Mapping[str, _Tags_Input_Shallow]

def _is_tagmap_mapinput_shallow(value: Any, /) -> TypeIs[_TagMap_MapInput_Shallow]:
    return (
            isinstance(value, Mapping)
            and all(
        isinstance(k, str)
        and _is_tagsinput_shallow(v)
        for k, v in value.items()
    )
    )

def _tagmap_map_converter(
        value: TagMap_MapInput, /, *,
        # params:
        category_fallback: str = Tag.CATEGORY_FALLBACK,
        tag_to_category: Tags | dict[str, str] | None = None
) -> TagMap_MapData:
    # included for safety; accepts unchecked user input
    if not _is_tagmap_mapinput_shallow(value):
        raise TypeError(
            f"_tagmap_map_converter cannot accept "
            f"the provided {type(value)}: {value!r} for {TagMap.__name__} __init__, "
            f"expected type {TagMap_MapInput.__name__}."
        )

    return MappingProxyType({
        k: SimpleTags(
            tags,
            category_fallback=category_fallback,
            tag_to_category=tag_to_category
        ) for k, tags in value.items()
    })


# tag map

@frozen(kw_only=True)
class TagMap[TagMapType: Enum](SerializableModelWithSimpleTags):
    omit_none: ClassVar[bool] = False

    # attrs

    type: TagMapType
    map:  TagMap_MapData = field(converter=_tagmap_map_converter)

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
            ignore_unknown_fields: bool = True,
            tag_category_fallback: str  = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Tags | None = None,
            # sys:
            _type_args: tuple[Any, ...] = ()
    ) -> Self:
        return cls._deserialize(
            serialized,
            ignore_unknown_fields=ignore_unknown_fields,
            skip_none=False,
            tag_category_fallback=tag_category_fallback,
            tag_to_category=tag_to_category,
            _type_args=_type_args
        )

    # tags util

    def get_tag_to_category(
            self, /, *,
            # param(s):
            priority_ordered_list: Sequence[str] | None = None
    ) -> Mapping[str, str]:
        return Tags.combine(
            *self.map.values()
        ).get_tag_to_category(priority_ordered_list=priority_ordered_list)

    def get_tag_to_categories_cumul(self, /) -> Mapping[str, tuple[str, ...]]:
        return Tags.combine(
            *self.map.values()
        ).get_tag_to_categories_cumul()
