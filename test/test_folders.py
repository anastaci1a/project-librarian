# dep

from library._util.file import FileSystem # prot access only for testing
from library.core       import Library
from library.core.data  import Folder

from _util import random_metas


# tests

def test_folders_create_load(lib: Library, /, *, amt_default: int) -> set[Folder]:
    print(f"enter the amount of folders to create/remove... (0-1000)")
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
    if amt == 0: print("skipped.\n"); return set()

    metas = random_metas(amt)

    lib_amt_orig = len(lib.folders)
    lib_amt_full = lib_amt_orig + amt

    folders = lib.folders_create(
        *metas,
        rename_collisions=True,
        allow_overwrite=False, # (redundant, technically)
        refresh_meta=False
    )

    assert len(folders) == amt
    assert len(lib.folders) == lib_amt_full
    for f in folders:
        assert f.path_root.is_dir()
        assert f.path_meta.is_file()
    print(f"created and loaded {amt} folder(s).\n")

    return folders

def test_folders_detach_reload_purge_delete(lib: Library, folders: set[Folder]) -> set[Folder]:
    amt, lib_amt_full = len(folders), len(lib.folders)
    lib_amt_orig = lib_amt_full - amt
    if amt == 0: return set()

    user_input = input(f"press enter to detach/reload/purge/delete the {amt} folder(s)... (type anything to skip) ")
    if user_input != "": print("skipped.\n"); return folders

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

    return folders


# cumul

def test_library_modif(lib: Library, folders_amt_default: int = 10) -> set[Folder]:
    folders = test_folders_create_load(lib, amt_default=folders_amt_default)
    folders = test_folders_detach_reload_purge_delete(lib, folders)

    return folders
