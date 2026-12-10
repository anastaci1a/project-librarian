# dep

from pathlib import Path

from library._util.file import FileSystem
from library.core       import Library

from util import random_metas


# const

LIBRARY_ROOT = "./test/example-library-root"


# tests

def test_library_init() -> Library:
    root = Path(LIBRARY_ROOT)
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

def test_library_rescan(lib: Library) -> None:
    input("press enter to rescan...")
    start_amt = len(lib.folders); lib.rescan()

    for f in lib.folders.values():
        assert f.path_root.is_dir()
        assert f.path_meta.is_file()
    assert lib._paths.cached_json.is_file()
    print(f"found and loaded {len(lib.folders) - start_amt} new folders.\n")

def test_library_modif(lib: Library, /, *, amt_default: int = 5) -> None:
    print(f"enter the amount folders to create/remove... (0-1000)")
    amt = -1
    while amt < 0 or amt > 1000:
        try:
            amt = input("> ")
            if amt == "":
                amt = amt_default
                print(f"> {amt_default} (default)")
                continue
            amt = int(amt)
        except ValueError:
            amt = -1
    if amt == 0: print("skipped.\n"); return

    metas = random_metas(amt)

    lib_amt_orig = len(lib.folders)
    lib_amt_full = lib_amt_orig + amt

    folders = lib.folders_create(
        *metas,
        rename_collisions=True,
        allow_overwrite=False, # (redundant, technically)
        refresh_meta=True
    )

    assert len(folders) == amt
    assert len(lib.folders.keys()) == lib_amt_full
    for f in folders:
        assert f.path_root.is_dir()
        assert f.path_meta.is_file()
    print(f"created and loaded {amt} folder(s).\n")

    user_input = input(f"press enter to detach/reload/purge/delete the {amt} folder(s)... (type anything to skip) ")
    if user_input != "": print("skipped.\n"); return

    lib.folders_detach(*folders)

    assert len(lib.folders.keys()) == lib_amt_orig
    print(f"detached {amt} folder(s) from the library.")

    folders = lib.folders_load( # overwrites old folders refs
        *[f.name for f in folders],
        create_if_missing=False
    )

    assert len(folders) == amt
    assert len(lib.folders) == lib_amt_full
    print(f"reloaded {amt} folder(s) into the library.")

    lib.folders_purge(*folders)

    assert len(lib.folders) == lib_amt_orig
    for f in folders:
        assert not f.path_meta.is_file()
        assert f.path_root.is_dir()
        assert len(FileSystem.get_children(f.path_root)) == 1
    print(f"purged {amt} folder(s) from the library.")

    for f in folders:
        f.path_root.rmdir()
        assert not f.path_root.is_dir()
    print(f"deleted {amt} folder(s).\n")

def test_library_purge(lib: Library) -> None:
    user_input = input("type anything to purge and deactivate library... (WILL DELETE TAGS) ")
    if user_input == "": print("skipped.\n"); return
    lib.purge_entire()

    assert not lib.is_active
    print("done.\n")


# main

if __name__ == "__main__":
    print()
    lib = test_library_init()
    test_library_rescan(lib)
    test_library_modif(lib)
    test_library_purge(lib)
