# dep

from enum   import Enum
from math   import ceil
from random import choice, randrange, sample, shuffle
from typing import Callable, Sequence

from library.core.data import Meta, TagMap, Tags

from .const import AI_COULD_NEVER, ALPHANUM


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

def random_tags(
        amt: int = 10,
        /, *,
        collisions_percent: float = 0.3,
        categories_amt: int | None = None,
        name_pool: Sequence[str] = AI_COULD_NEVER
) -> Tags:
    if collisions_percent > 0.5:
        raise ValueError(
            f"The value {collisions_percent} "
            f"is out of the acceptable range "
            f"for collisions_percent (0 to 0.5)."
        )

    amt_unique = ceil(amt * (1 - collisions_percent))
    amt_dupes  = amt - amt_unique

    name_pool_set = set(name_pool)
    name_pool = tuple(name_pool_set)
    while amt_unique > len(name_pool_set):
        name_pool_set.add(
            random_bigname(prefix_part=lambda : choice(name_pool))
        )
        if amt_unique == len(name_pool_set):
            name_pool = tuple(name_pool)

    amt_categories = categories_amt or max(2, ceil(amt_unique * 0.5))

    if amt_categories > amt_unique or (amt_dupes > 0 and amt_categories == 1):
        raise ValueError(
            f"The value {amt_categories} "
            f"is out of the acceptable range "
            f"for categories_amt. "
            f"It must be <= the requested number of unique tags: "
            f"ceil(a * (1 - collisions_percent)), "
            f"and >=2 when collisions_percent > 0."
        )

    if len(name_pool) < amt_unique:
        raise ValueError(
            f"The provided name_pool only has {len(name_pool)} elements, "
            f"while {amt_unique} unique tag names were requested. "
        )

    categories_set = set()
    while len(categories_set) < amt_categories:
        categories_set.add("".join([
            choice(ALPHANUM).upper()
            for _ in range(randrange(2, 3))
        ]))
    categories = tuple(categories_set)

    # 100% unique names among categories (requires: amt_unique >= len(tag_name_pool))
    tags = [(
        # category
        choice(categories),
        # name
        name.lower()
    ) for name in sample(
        name_pool, amt_unique + (amt % 2) # one extra for odd amts
    )]

    if amt_dupes == 0:
        return Tags(tags)

    if amt_categories > amt_unique:
        raise ValueError(
            f"The value {amt_categories} "
            f"is out of the acceptable range "
            f"for tag_categories_amt. "
            f"It must be <= the requested number of unique tags: "
            f"ceil(a * (1 - percent_collisions))"
        )

    return Tags.combine(tags, ((
            # random existing tag name in different category
            choice(tuple(categories_set - {t[0]})), t[1]
        ) for t in sample(tags, amt_dupes)
    ))

def random_tagmap[MapType: Enum](
        map_type: MapType,
        keys_amt: int = 3,
        tag_amt:  int = 20,
        /, *,
        tag_name_pool: Sequence[str] = AI_COULD_NEVER
) -> TagMap[MapType]:
    tagset = list(random_tags(tag_amt, collisions_percent=0.5, name_pool=tag_name_pool))
    shuffle(tagset)
    tags_disjunct = [tagset[i::keys_amt] for i in range(keys_amt)]

    keys: set[str] = set()
    while len(keys) < keys_amt:
        keys.add("".join([
            choice(ALPHANUM).upper()
            for _ in range(randrange(2, 3))
        ]))

    return TagMap[MapType](
        type=map_type, map={
            k: t for k, t in zip(keys, tags_disjunct)
        }
    )

def random_metas(
        amt: int,
        /, *,
        tag_amt: int = 50,
        nameparts_joined_by: str = " "
) -> tuple[Meta, ...]:
    get_name_prefix_part = (
        (lambda : choice(AI_COULD_NEVER).replace(" ", nameparts_joined_by))
        if nameparts_joined_by != " " else lambda : choice(AI_COULD_NEVER)
    )
    tagset = list(random_tags(tag_amt, collisions_percent=0.5))
    shuffle(tagset)
    tags_disjunct = [tagset[i::amt] for i in range(amt)]

    return tuple(
        Meta(
            name=random_bigname(
                prefix_part=get_name_prefix_part,
                joined_by=nameparts_joined_by
            ),
            tags=Tags(t)
        ) for t in tags_disjunct
    )
