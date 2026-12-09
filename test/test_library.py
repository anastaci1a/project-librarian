# dep

from random import randrange

from library.core      import Library
from library.core.data import Meta


# const

LIBRARY_ROOT = "./test/example-library-root"


# tests

def test_library_init() -> Library:
    input(f"press enter to load library at \"{LIBRARY_ROOT}\"...")
    lib = Library(LIBRARY_ROOT, load_cache=False)
    print("initialized.", end=" ")

    assert lib._paths.config_json.is_file()
    cache_exists = lib._paths.cached_json.is_file()

    if not cache_exists:
        print(f"(cache does not exist)\n")
        return lib
    print()

    lib.load_cache()
    cached = len(lib.folders)
    print(f"loaded {cached} cached folders.\n")

    assert lib._paths.root.is_dir()

    return lib

def test_library_rescan(lib: Library) -> None:
    input("press enter to rescan...")
    start_amt = len(lib.folders); lib.rescan()
    print(f"found and loaded {len(lib.folders) - start_amt} new folders.\n")

    for f in lib.folders.values():
        assert f.path_root.is_dir()
        assert f.path_meta.is_file()

    assert lib._paths.cached_json.is_file()

def test_library_modif(lib: Library) -> None:
    folder_name = input(f"enter a folder to create... (type SKIP to skip)\n> ")
    if folder_name == "SKIP": print("(skipped.)\n"); return
    if folder_name == "":
        names = ("bruh-moment", "hihihihihihi", "what's-up", "asbestos", "mr-cool-guy", "knock-knock", "who's-there", "folder")
        folder_name = f"{names[randrange(0, len(names)-1)]}-{randrange(0, 99)}"
        print(f"> {folder_name} (random fallback)")

    (folder,) = lib.folders_create(
        Meta(
            name=folder_name,
            tags={"Label": {"Cool Projects"}}
        ),
        refresh_meta=True
    )
    print(f"done. (library now contains {len(lib.folders)} folders.)\n")

    assert folder.path_root.is_dir()
    assert folder.path_meta.is_file()

def test_library_purge(lib: Library) -> None:
    user_input = input("type anything to purge... (WILL DELETE TAGS) ")
    if user_input == "": print("(skipped.)\n"); return
    lib.purge_all()
    print("done.\n")


# main

if __name__ == "__main__":
    print()
    lib = test_library_init()
    test_library_rescan(lib)
    test_library_modif(lib)
    test_library_purge(lib)
