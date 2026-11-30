# dep

from abc     import ABC
from pathlib import Path
from typing  import Self

from attrs import field, frozen

from ..file  import SomePath
from .serial import SerializableModel
from .values import SerializablePath


# config

@frozen(kw_only=True)
class Config(SerializableModel, ABC):
    # attr

    config_json: SerializablePath = field(default=SerializablePath("config.json"), converter=SerializablePath)

    # config-specific

    @classmethod
    def read_write(
            cls,
            root: SomePath,
            /, *,
            # params:,
            config_provided:          Self | None,
            config_create_if_missing: bool,
            config_allow_overwrite:   bool
    ) -> Self:
        config_was_provided = config_provided is not None
        config_json = config_provided.config_json if config_was_provided else cls().config_json # use default path
        infile = Path(root, config_json)

        try:
            config_found = cls.read(Path(root) / infile)

            if not config_was_provided or config_found == config_provided:
                # use found config, don't overwrite
                return config_found
            elif config_allow_overwrite:
                # use newly-provided config, overwrite
                config_to_write = config_provided
            else:
                raise FileExistsError(
                    f"Attempted to create the configuration file "
                    f"{infile!r} which already exists, "
                    f"but config_allow_overwrite was disabled."
                )
        except FileNotFoundError:
            # none found, use provided/newly-instantiated config
            config_to_write = config_provided or cls()
            if not config_create_if_missing:
                raise FileNotFoundError(
                    f"Attempted to load the configuration file "
                    f"{infile!r} which doesn't exist, "
                    f"but config_create_if_missing was disabled."
                )

        config_to_write.write(infile)
        return config_to_write


# configurable

class Configurable:
    pass