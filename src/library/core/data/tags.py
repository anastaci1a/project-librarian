# dep

import re

from collections import defaultdict
from types       import MappingProxyType
from typing      import Any, ClassVar, Collection, KeysView, Iterable, Iterator, Mapping, Self, Sequence, TypeIs, cast, override

from ..._util.data.serial import SerializableValue
from ..._util.file        import JSONValue


# tag input typing

type TagInput = str | tuple[str, str]

def _is_taginput(value: Any, /) -> TypeIs[TagInput]:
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
            self, unparsed: TagInput | Self, /, *,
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

    # sys

    @property
    def __key(self) -> tuple:
        return self.category, self.tag

    @override
    def __hash__(self) -> int:
        return hash(self.__key)

    @override
    def __eq__(self, other: object) -> bool:
        if isinstance(other, Tag):
            return self.__key == other.__key
        return NotImplemented

    # serial

    @override
    @classmethod
    def _parse(
            cls, unparsed: TagInput, /, *,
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

type TagsListInput = Iterable[TagInput | Tag]
type TagsMapInput  = Mapping[str, Iterable[str]]

type TagsInput = TagsListInput | TagsMapInput
type TagsData  = Mapping[str, tuple[str, ...]]

def _is_valid_iterable(value: Any, /) -> TypeIs[Iterable[Any]]:
    return (
        isinstance(value, Iterable)
        and not isinstance(value, (str, bytes, Mapping))
    )

def _is_valid_mapping(value: Any, /) -> TypeIs[Mapping[Any, Any]]:
    return (
        isinstance(value, Mapping)
        and all(
            isinstance(k, str)
            for k in value
        )
    )


# multi-tag collection

class Tags(SerializableValue[TagsInput, TagsData], Collection[Tag]):
    # init

    # noinspection PyMissingConstructor
    def __init__(
            self, unparsed: TagsInput | Self, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Self | None = None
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
            cls, unparsed: TagsInput | Self, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Self | None = None
    ) -> TagsData:
        if isinstance(unparsed, Tags):
            return unparsed._data

        data: dict[str, tuple[str, ...]] = {}
        if _is_valid_mapping(unparsed):
            for category, names_unparsed in unparsed.items():
                if not _is_valid_iterable(names_unparsed):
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
        elif _is_valid_iterable(unparsed):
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
            cls, unparsed: TagInput | Tag, /, *,
            # params:
            category_fallback: str = Tag.CATEGORY_FALLBACK,
            tag_to_category: Mapping[str, str] | Self | None = None
    ) -> Tag:
        if isinstance(unparsed, Tag):
            return unparsed

        if isinstance(unparsed, str):
            tag_to_category = cls.__parse_tag_to_category(tag_to_category)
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

    def serialize_lossy(
            self, /, *,
            # param(s):
            do_sort: bool = False,
            tag_to_category: Mapping[str, str] | Self | None = None
    ) -> JSONValue:
        tag_to_category = self.__parse_tag_to_category(tag_to_category)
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
    def combine(cls, /, *to_combine: TagsInput | Self) -> Self:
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
    def _is_input_type(cls, obj: object, /) -> TypeIs[TagsInput]:
        return (
            isinstance(obj, cls)
            or _is_valid_mapping(obj)
            or _is_valid_iterable(obj)
        )

    # priv util

    @classmethod
    def __parse_tag_to_category(
            cls, tag_to_category: Mapping[str, str] | Self | None, /
    ) -> Mapping[str, str]:
        if tag_to_category is None:
            return MappingProxyType({})
        if isinstance(tag_to_category, Mapping):
            return tag_to_category
        return tag_to_category.get_tag_to_category()
