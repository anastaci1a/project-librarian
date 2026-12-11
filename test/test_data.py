# dep

from library._util import JSONFile # prot access only for testing

from library.core.data import Meta, Tags

# tests

def test_meta():
    print("META TEST")

    meta = Meta(tags={"Status": {"Inactive"}})
    print("1:", meta)
    # expected: Meta(name="Untitled", ..., tags: Mapping[str, frozenset[str]], ...)

    meta_dict = meta.serialize()
    print("2:", meta_dict)
    # expected: {"name": "Untitled", ..., "tags": dict[str, list[str]], ...}

    testfile = "./test.temp.json"
    JSONFile.write(testfile, meta_dict)
    meta_dict_fromfile = JSONFile.read(testfile)
    print("3:", meta_dict_fromfile)
    # expected: {"name": "Untitled", ..., "tags": dict[str, list[str]], ...}

    meta_from_file = Meta.deserialize(meta_dict_fromfile)
    print("4:", meta_from_file)
    # expected: Meta(name="Untitled", ..., tags: Mapping[str, frozenset[str]], ...)

    print("5:", meta == meta_from_file)
    # expected: True

def test_tags():
    print("TAG TEST")

    combined_immut = Tags.combine(
        {"Category": {"Package"}, "Language": {"Java"}},
        {"Category": {"Mobile"}, "Language": {"Kotlin"}},
        {"Category": {"Web"}, "Language": {"HTML", "Typescript"}}
    )
    print("1:", combined_immut.serialize())
    # expected: {"Category": ["Mobile", "Package", "Web"], "Language": ["HTML", "Java", "Kotlin", "Typescript"]}


# main

if __name__ == "__main__":
    test_meta()
    test_tags()
