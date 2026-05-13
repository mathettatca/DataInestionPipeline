from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from building_block.domain.response import Response

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    """Abstract base — định nghĩa CRUD signature dùng chung cho mọi backend."""

    @abstractmethod
    async def create(self, entity: T) -> Response[T]: ...

    @abstractmethod
    async def get_by_id(self, id: str) -> Response[T | None]: ...

    @abstractmethod
    async def list(
        self,
        filter: dict | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> Response[list[T]]: ...

    @abstractmethod
    async def update(self, id: str, patch: dict) -> Response[T]: ...

    @abstractmethod
    async def delete(self, id: str) -> Response[bool]: ...
