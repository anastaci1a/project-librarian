# dep

from library.core import Library

from test_library import test_library_init, test_library_rescan


# tests

def test_librarian(lib: Library):
    pass


# main

if __name__ == "__main__":
    lib = test_library_init()
    test_library_rescan(lib)
    test_librarian(lib)
