# dep

from random import choice, randrange
from typing import Callable

from library.core.data import Meta, Tag, Tags

# const

ALPHANUM = "abcdefghijklmnopqrstuvwxyz0123456789"

AI_COULD_NEVER = [
    "bruh moment", "hihihihihihi", "what's up", "asbestos", "cooltown", "that's where I live btw", "live, laugh, love",
    "mister cool guy", "missus cool girl", "mx cool person", "(I'm so inclusive)", "(the most inclusive person to ever exist)",
    "knock knock", "who's there", "folder", "folder who", "foldern't'cha glad there's a folder here",
    "orangutan", "tangerine", "bubble bath", "some stay dry and others feel the pain", "chocolate rain",
    "me when", "I'm programming", "programming style", "and being so referencial and humorous",
    "this is such a", "good use of my time", "=)", "literally so wholesomesauce", "nobody does it like me", "(ai could never)",
    "fwick you", "(but not really)", "darny darn shmarn", "(but yes really)", "ewwiieeeee", "so icky gross",
    "istg", "smh", "my head", "is shaking", "literally", "(trust)", "(and nobody cared)", "(but nobody came)", "(except you...)",
    "what", "why", "who tf are you", "I'm confused", "I'm lost", "and distrustful", "(but distrustfully)"
]


# util

def random_name() -> str:
    return choice(AI_COULD_NEVER)

def random_bigname(
        *,
        prefix_part: Callable[[], str] = random_name,
        joined_by: str = " "
) -> str:
    return joined_by.join([
        prefix_part()
        for _ in range(randrange(1, 4))
    ])

def random_tagset() -> Tags:
    return Tags({
        # category
        "".join([
            # char
            choice(ALPHANUM) for _ in range(randrange(1, 5))
        ]).upper():
        # names
        set(
            # name
            "".join([
                # char
                choice(ALPHANUM) for _ in range(randrange(1, 5))
            ]).lower() for _ in range(randrange(10, 20))
        ) for _ in range(randrange(10, 20))
    })

def random_metas(amt: int, /, joined_by: str = " ") -> tuple[Meta, ...]:
    name_prefix_part = (
        (lambda : choice(AI_COULD_NEVER).replace(" ", joined_by))
        if joined_by != " " else lambda : choice(AI_COULD_NEVER)
    )
    tagset = tuple(
        Tag((category, name))
        for category, names in random_tagset().data.items()
        for name in names
    )
    random_tags = lambda : set(
        choice(tagset) for _ in range(randrange(5, 15))
    )
    return tuple(
        Meta(
            name=random_bigname(
                prefix_part=name_prefix_part,
                joined_by=joined_by
            ),
            tags=random_tags()
        ) for _ in range(amt)
    )
