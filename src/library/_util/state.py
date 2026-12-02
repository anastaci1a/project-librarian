# dep

from abc       import ABC, abstractmethod
from functools import wraps
from typing    import Callable, override


# priv state helper superclass

class _WithActiveState(ABC):
    @property
    @abstractmethod
    def is_active(self, /) -> bool:
        pass


# state gate wrappers

def requires_active(method: Callable) -> Callable:
    @wraps(method)
    def guarded(self: _WithActiveState, /, *args, **kwargs):
        if not self.is_active:
            raise RuntimeError(
                f"This operation cannot be performed while this {type(self).__name__!r} instance is inactive."
            )
        return method(self, *args, **kwargs)
    return guarded

def requires_inactive(method: Callable) -> Callable:
    @wraps(method)
    def guarded(self: _WithActiveState, /, *args, **kwargs):
        if self.is_active:
            raise RuntimeError(
                f"This operation cannot be performed while this {type(self).__name__!r} instance is active."
            )
        return method(self, *args, **kwargs)
    return guarded


# impl'd state superclass

class WithActiveState(_WithActiveState):
    @property
    @override
    def is_active(self) -> bool:
        if not hasattr(self, "_WithActiveState__is_active"):
            # falsey if not assigned
            return False
            # err if not assigned
            # raise RuntimeError(
            #     f"This {self.__class__.__name__} instance was never activated/deactivated."
            # )
        return self.__is_active

    @requires_inactive
    def _activate(self) -> None:
        self.__is_active = True

    @requires_active
    def _deactivate(self) -> None:
        self.__is_active = False
