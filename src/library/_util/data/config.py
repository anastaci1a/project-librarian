# dep

from types  import get_original_bases
from typing import Self, ClassVar, NoDefault, TypeVar, cast, get_args, get_origin

from ..attrs import has_no_arg_init
from ..file  import JSONFile, SomePath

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
            config_provided:          Self | None = None,
            config_create_if_missing: bool,
            config_allow_overwrite:   bool
    ) -> Self:
        try:
            config_found_json = JSONFile.read(infile)
        except FileNotFoundError:
            # none found, use provided/newly-instantiated config
            config_found, config_found_json = None, None
            if not config_create_if_missing:
                raise FileNotFoundError(
                    f"Attempted to load the configuration file "
                    f"{infile!r} which doesn't exist, "
                    f"but config_create_if_missing was disabled."
                )
        else:
            config_found = cls.deserialize(config_found_json)

        # fallback chain
        config_preferred = config_provided or config_found
        if config_preferred is None:
            if not has_no_arg_init(cls):
                raise ValueError(
                    f"Attempted to use the no-arg default for class {cls.__name__!r} "
                    f"after failing to load {infile!r}, but none is available."
                )
            config_preferred = cls()
        config_preferred_json = config_preferred.serialize()

        # file is up-to-date, don't overwrite
        if config_found_json == config_preferred_json:
            return config_preferred

        # file doesn't exist or is not up-to-date, overwrite
        if config_found is not None and not config_allow_overwrite:
            raise FileExistsError(
                f"Attempted to create the configuration file "
                f"{infile!r} which already exists, "
                f"but config_allow_overwrite was disabled."
            )

        JSONFile.write(infile, config_preferred_json)
        return config_preferred


# configurable

class Configurable[T: Config]:
    # runtime type

    __ConfigType: ClassVar[type[Config]]

    # noinspection PyPep8Naming
    @property
    def _ConfigType(self) -> type[T]:
        return cast(type[T], self.__ConfigType)

    # init

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        for base in get_original_bases(cls):
            if get_origin(base) is Configurable:
                (arg,) = get_args(base)
                if isinstance(arg, TypeVar) and arg.__default__ is not NoDefault:
                    arg = arg.__default__ # support default
                if isinstance(arg, type) and issubclass(arg, Config):
                    cls.__ConfigType = arg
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
