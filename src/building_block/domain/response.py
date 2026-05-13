from dataclasses import dataclass
from enum import Enum
from typing import Generic, TypeVar

T = TypeVar("T")


class ResponseStatus(str, Enum):
    OK = "ok"
    ERROR = "error"


@dataclass(frozen=True)
class Response(Generic[T]):
    status: ResponseStatus
    data: T | None = None
    message: str | None = None

    @classmethod
    def ok(cls, data: T | None = None, message: str | None = None) -> "Response[T]":
        return cls(status=ResponseStatus.OK, data=data, message=message)

    @classmethod
    def error(cls, message: str, data: T | None = None) -> "Response[T]":
        return cls(status=ResponseStatus.ERROR, data=data, message=message)

    @property
    def is_ok(self) -> bool:
        return self.status == ResponseStatus.OK

    @property
    def is_error(self) -> bool:
        return self.status == ResponseStatus.ERROR
