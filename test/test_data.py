# dep

from pathlib import Path

from library._util import JSONFile, SomePath # prot access only for testing

from library.core.data import Meta, Tags

from _util import random_metas, random_tags


# const

META_TEMP_FILE = "./test/meta_temp.json"


# tests

def test_tags_full_serial_integrity(tag_amt: int = 50):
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

def test_tags_lossy_serial_integrity(tag_amt: int = 50):
    user_input = input(f"press enter to test tags lossy serialization... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    tags = random_tags(tag_amt)

    assert len(tags) == tag_amt

    tags_serialized = tags.serialize_lossy()
    tags_deserialized = Tags.deserialize(tags_serialized, category_map=tags)

    assert len(tags_deserialized) == tag_amt
    assert len(tags_deserialized.categories) == len(tags.categories)
    assert tags == tags_deserialized

    print("done.\n")

def test_tags_combine_integrity(tag_amt: int = 50):
    user_input = input(f"press enter to test combining tags... (type anything to skip) ")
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

def test_meta_read_write_integrity(outfile: SomePath, /) -> None:
    user_input = input(f"press enter to test metadata reads/writes... (type anything to skip) ")
    if user_input != "": print("skipped.\n")

    outfile_path = Path(outfile)

    unknown_fields = {
        f"extra_field_{i}": f"unknown value {i}"
        for i in range(10)
    }
    JSONFile.write(outfile_path, unknown_fields)

    assert outfile_path.is_file()

    (meta,) = random_metas(1)
    meta.write(outfile_path, preserve_unknown_fields=True)

    assert outfile_path.is_file()

    outfile_json = JSONFile.read(outfile_path)
    meta_from_file = Meta.read(outfile_path)
    outfile_path.unlink()

    assert not outfile_path.is_file()
    assert meta == meta_from_file
    assert isinstance(outfile_json, dict)
    for k, v in unknown_fields:
        assert k in outfile_json
        assert outfile_json[k] == v

    meta.write(outfile_path, preserve_unknown_fields=False)

    assert outfile_path.is_file()

    outfile_json = JSONFile.read(outfile_path)
    meta_from_file = Meta.read(outfile_path)
    outfile_path.unlink()

    assert not outfile_path.is_file()
    assert meta == meta_from_file
    assert isinstance(outfile_json, dict)
    for k, v in unknown_fields:
        assert k not in outfile_json

    print("done.\n")


# main

if __name__ == "__main__":
    print()
    test_tags_full_serial_integrity()
    test_tags_lossy_serial_integrity()
    test_tags_combine_integrity()
    test_meta_read_write_integrity(META_TEMP_FILE)
