# dep

import attrs


# util

def has_no_arg_init(cls: type, /) -> bool:
    if not attrs.has(cls):
        raise TypeError(f"{cls} is not an attrs class")

    # noinspection PyDataclass
    return all(
        field.default is not attrs.NOTHING
        for field in attrs.fields(cls)
        if field.init
    )
