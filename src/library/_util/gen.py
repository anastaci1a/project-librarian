# dep

from uuid import uuid4


# generators

class Generator:
    @staticmethod
    def uuid() -> str:
        return str(uuid4())
