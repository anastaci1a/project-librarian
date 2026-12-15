# dep

from enum    import Enum
from pathlib import Path

# noinspection PyProtectedMember
from library._util     import Ansi, Generator, JSONFile, SomePath
from library.core.data import Meta, SimpleTags, TagMap, Tags

from _util import random_metas, random_tagmap, random_tags


# const

META_TEMP_FILE = "./test/meta_temp.json"


# tests

def test_tags_serial_integrity(*, tag_amt: int = 50):
    user_input = input(f"press enter to test tags serialization... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    tags = random_tags(tag_amt)

    assert len(tags) == tag_amt

    tags_serialized = tags.serialize()
    tags_deserialized = Tags.deserialize(tags_serialized)

    assert len(tags_deserialized) == tag_amt
    assert len(tags_deserialized.categories) == len(tags.categories)
    assert tags == tags_deserialized

    print("done.\n")

def test_tags_combine_integrity(*, tag_amt: int = 50):
    user_input = input(f"press enter to test tags lossy serialization... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    tags = random_tags(tag_amt)
    tags_disjunct = tuple(
        Tags((c, n) for n in tags.data[c])
        for c in tags.categories
    )

    assert len(tags.categories) == len(tags_disjunct) > 1

    tags_reconstr = Tags.combine(
        *tags_disjunct
    )

    assert tags == tags_reconstr

    print("done.\n")

def test_simpletags_serial_integrity(*, tag_amt: int = 50):
    user_input = input(f"press enter to test simpletags [lossy] serialization... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    tags = SimpleTags(random_tags(tag_amt))
    tag_to_category = tags.get_tag_to_category()

    assert len(tags) == tag_amt

    tags_serialized = tags.serialize(tag_to_category=tag_to_category)
    tags_deserialized = SimpleTags.deserialize(tags_serialized, tag_to_category=tag_to_category)

    assert len(tags_deserialized) == tag_amt
    assert len(tags_deserialized.categories) == len(tags.categories)
    assert tags == tags_deserialized

    category_fallback = Generator.uuid()
    tags_deserialized_doctored = SimpleTags.deserialize(
        tags_serialized,
        category_fallback=category_fallback
    )

    tag_to_categories_cumul = tags.get_tag_to_categories_cumul()
    dupes = {
        name for name, categories in tag_to_categories_cumul.items()
        if len(categories) > 1
    }

    assert len(dupes) > 0
    assert all(
        dupe in tags_deserialized_doctored.data[category_fallback]
        and all(
            dupe in tags_deserialized_doctored.data[category]
            for category in tag_to_categories_cumul[dupe]
            if category != tag_to_category[dupe]
        )
        for dupe in dupes
    )

    print("done.\n")

def test_tagmap_serial_integrity(*, keys_amt: int = 5, tag_amt: int = 50):
    user_input = input(f"press enter to test tagmap serialization... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    class ExampleMapType(Enum):
        EXAMPLE = 0

    tagmap = random_tagmap(ExampleMapType.EXAMPLE, keys_amt, tag_amt)
    tag_to_category = tagmap.get_tag_to_category()

    tagmap_serialized = tagmap.serialize(tag_to_category=tag_to_category)
    tagmap_deserialized = TagMap[ExampleMapType].deserialize(
        tagmap_serialized, tag_to_category=tag_to_category
    )

    assert tagmap == tagmap_deserialized

    category_fallback = Generator.uuid()
    tagmap_deserialized_doctored = TagMap[ExampleMapType].deserialize(
        tagmap_serialized, tag_category_fallback=category_fallback
    )

    assert tagmap != tagmap_deserialized_doctored

    dupes_were_tested = False
    for tags, tags_deserialized_doctored in zip(tagmap.map.values(), tagmap_deserialized_doctored.map.values()):
        tag_to_categories_cumul_local = tags.get_tag_to_categories_cumul()

        dupes = {
            name for name, categories in tag_to_categories_cumul_local.items()
            if len(categories) > 1
        }

        if len(dupes) > 0:
            assert category_fallback in tags_deserialized_doctored.data
            assert all(
                # dupe was missing category: and reverted to category_fallback
                dupe in tags_deserialized_doctored.data[category_fallback]
                # all identically-named tags in different categories remained categorized
                and all(
                    dupe in tags_deserialized_doctored.data[category]
                    for category in tag_to_categories_cumul_local[dupe]
                    if category != tag_to_category[dupe]
                )
                for dupe in dupes
            )
            dupes_were_tested = True

    print("done.\n")

    if not dupes_were_tested:
        print(
            f"{Ansi.F_ITALIC}{Ansi.F_BOLD}"
            f"(WARNING: duplicates were not tested. "
            f"please rerun with a different random seed to try again.)"
            f"{Ansi.F_RESET}\n"
        )

def test_meta_serial_integrity(*, tag_amt: int = 50) -> None:
    user_input = input(f"press enter to test meta serialization... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    category_fallback = Generator.uuid()

    (meta,) = random_metas(1, tag_amt=tag_amt)
    meta_serialized = meta.serialize(
        tag_to_category=meta.tags
    )
    meta_deserialized = Meta.deserialize(
        meta_serialized,
        tag_category_fallback=category_fallback
    )

    dupes = {
        name for name, categories in meta.tags.get_tag_to_categories_cumul().items()
        if len(categories) > 1
    }

    assert len(dupes) > 0
    for dupe in dupes:
        assert dupe in meta_deserialized.tags.data[category_fallback]

    print("done.\n")

def test_meta_read_write_integrity(outfile: SomePath, /, *, tag_amt: int = 50) -> None:
    user_input = input(f"press enter to test metadata reads/writes... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    outfile_path = Path(outfile)

    unknown_fields = {
        f"extra_field_{i}": f"unknown value {i}"
        for i in range(10)
    }
    JSONFile.write(outfile_path, unknown_fields)

    assert outfile_path.is_file()

    (meta,) = random_metas(1, tag_amt=tag_amt)
    JSONFile.write(
        outfile_path,
        meta.serialize(tag_to_category=meta.tags),
        if_exists_preserve_unknown_fields=True
    )

    assert outfile_path.is_file()

    outfile_json = JSONFile.read(outfile_path)
    meta_from_file = Meta.deserialize(
        outfile_json,
        tag_to_category=meta.tags
    )
    outfile_path.unlink()

    assert not outfile_path.is_file()
    assert meta == meta_from_file
    assert isinstance(outfile_json, dict)
    for k, v in unknown_fields.items():
        assert k in outfile_json
        assert outfile_json[k] == v

    JSONFile.write(
        outfile_path,
        meta.serialize(tag_to_category=meta.tags),
        if_exists_preserve_unknown_fields=False
    )

    assert outfile_path.is_file()

    outfile_json = JSONFile.read(outfile_path)
    meta_from_file = Meta.deserialize(
        JSONFile.read(outfile_path),
        tag_to_category=meta.tags
    )
    outfile_path.unlink()

    assert not outfile_path.is_file()
    assert meta == meta_from_file
    assert isinstance(outfile_json, dict)
    for k in unknown_fields:
        assert k not in outfile_json

    print("done.\n")


# main

def test_data():
    test_tags_serial_integrity()
    test_tags_combine_integrity()
    test_simpletags_serial_integrity()
    test_tagmap_serial_integrity()
    test_meta_serial_integrity()
    test_meta_read_write_integrity(META_TEMP_FILE)

if __name__ == "__main__":
    print()
    test_data()
