# dep
from types  import get_original_bases
from typing import Self, ClassVar, cast, get_origin, get_args

from ..file  import SomePath
from .serial import SerializableModel


# config

class Config(SerializableModel):
    # factory

    @classmethod
    def read_write(
            cls,
            infile: SomePath,
            /, *,
            # params:,
            config_provided:          Self | None,
            config_create_if_missing: bool,
            config_allow_overwrite:   bool
    ) -> Self:
        try:
            config_found = cls.read(infile)

            if config_provided is None or config_found == config_provided:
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

class Configurable[T: Config]:
    # generics

    _config_type: ClassVar[type[Config]]

    # init

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        for base in get_original_bases(cls):
            if get_origin(base) is Configurable:
                (arg,) = get_args(base)
                if isinstance(arg, type) and issubclass(arg, Config):
                    cls._config_type = arg
                    break

    # prop/setter

    @property
    def config(self) -> T:
        if not hasattr(self, "_Configurable__config"):
            raise AttributeError("Private configuration attribute was not assigned with _set_config.")
        return self.__config

    def _set_config(self, config: T) -> None:
        if hasattr(self, "_Configurable__config"):
            raise AttributeError("Private configuration attribute is a constant and cannot be reassigned.")
        self.__config = config

    def _init_config(
            self,
            infile: SomePath,
            /, *,
            config_provided: T | None = None,
            skip_read_write: bool,
            **kwargs
    ):
        if not skip_read_write:
            cfg = cast(
                T, self._config_type.read_write(
                    infile,
                    config_provided=config_provided,
                    **kwargs
                )
            )
        else:
            if config_provided is None:
                raise ValueError(
                    f"Cannot accept None as input config "
                    f"when skip_read_write is active."
                )
            cfg = config_provided
        self._set_config(cfg)