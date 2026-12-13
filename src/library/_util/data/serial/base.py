# dep

from abc    import ABC, abstractmethod
from typing import Self

from ...file import JSONValue


# base

class Serializable(ABC):
    @abstractmethod
    def serialize(self, /) -> JSONValue:
        """Serialize to `JSONValue`"""
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def deserialize(cls, serialized: JSONValue, /) -> Self:
        """Parse and initialize from `JSONValue`"""
        raise NotImplementedError
