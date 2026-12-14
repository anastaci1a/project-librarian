# dep

# noinspection PyProtectedMember
from library._util.file import SomePath
from library.core       import Library

from test_folders import test_folders


# const

LIBRARY_ROOT = "./test/example-library-root-temp" # "./test/example-library/root"


# tests

def test_library_init(root: SomePath, /) -> Library:
    input(f"press enter to create/load library at {root!r}...")
    lib = Library(root, load_cache=False)

    assert lib.is_active
    assert lib._paths.config_json.is_file()
    print("initialized.", end=" ")
    if not lib._paths.cached_json.is_file():
        print("(cache does not exist)\n")
        return lib
    print()

    lib.load_cache()
    cached = len(lib.folders)

    assert lib._paths.root.is_dir()
    print(f"loaded {cached} cached folders.\n")

    return lib

def test_library_rescan(lib: Library, /) -> None:
    input("press enter to rescan...")
    start_amt = len(lib.folders); lib.rescan()

    for f in lib.folders.values():
        assert f.path_root.is_dir()
        assert f.path_meta.is_file()
    assert lib._paths.cached_json.is_file()
    print(f"found and loaded {len(lib.folders) - start_amt} new folders.\n")

def test_library_purge(lib: Library) -> None:
    user_input = input("type anything to purge and deactivate library... (WILL DELETE TAGS) ")
    if user_input == "": print("skipped.\n"); return
    lib.purge_entire()

    assert not lib.is_active
    print("done.\n")


# main

def test_library():
    lib = test_library_init(LIBRARY_ROOT)
    test_library_rescan(lib)
    test_folders(lib)
    test_library_purge(lib)

if __name__ == "__main__":
    print()
    test_library()
