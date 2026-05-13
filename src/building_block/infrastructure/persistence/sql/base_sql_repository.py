from typing import ClassVar, Generic, TypeVar

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from building_block.domain.response import Response
from building_block.infrastructure.persistence.base_repository import BaseRepository

T = TypeVar("T")


class BaseSqlRepository(BaseRepository[T], Generic[T]):
    """Concrete repository cho SQL (SQLAlchemy AsyncSession).

    Subclass phải khai báo:
      - `model` (SQLAlchemy model class — bảng)
      - `mapper` (class có 2 static method: `to_row(entity) -> model`, `from_row(row) -> entity`)
    """

    model: ClassVar[type] = None  # type: ignore[assignment]
    mapper: ClassVar[type] = None  # type: ignore[assignment]

    def __init__(self, session: AsyncSession):
        if self.model is None:
            raise ValueError(f"{type(self).__name__} thiếu `model`")
        if self.mapper is None:
            raise ValueError(f"{type(self).__name__} thiếu `mapper`")
        self._session = session

    async def create(self, entity: T) -> Response[T]:
        try:
            row = self.mapper.to_row(entity)
            self._session.add(row)
            await self._session.flush()
            return Response.ok(data=self.mapper.from_row(row))
        except Exception as exc:
            return Response.error(message=f"SQL create failed: {exc}")

    async def get_by_id(self, id: str) -> Response[T | None]:
        try:
            row = await self._session.get(self.model, id)
            if row is None:
                return Response.ok(data=None, message="Not found")
            return Response.ok(data=self.mapper.from_row(row))
        except Exception as exc:
            return Response.error(message=f"SQL get_by_id failed: {exc}")

    async def list(
        self,
        filter: dict | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> Response[list[T]]:
        try:
            stmt = select(self.model).filter_by(**(filter or {})).offset(skip).limit(limit)
            rows = (await self._session.execute(stmt)).scalars().all()
            return Response.ok(data=[self.mapper.from_row(r) for r in rows])
        except Exception as exc:
            return Response.error(message=f"SQL list failed: {exc}")

    async def update(self, id: str, patch: dict) -> Response[T]:
        try:
            stmt = (
                update(self.model)
                .where(self.model.id == id)
                .values(**patch)
                .returning(self.model)
            )
            row = (await self._session.execute(stmt)).scalar_one_or_none()
            if row is None:
                return Response.error(message=f"Not found: {id}")
            return Response.ok(data=self.mapper.from_row(row))
        except Exception as exc:
            return Response.error(message=f"SQL update failed: {exc}")

    async def delete(self, id: str) -> Response[bool]:
        try:
            stmt = delete(self.model).where(self.model.id == id)
            result = await self._session.execute(stmt)
            return Response.ok(data=(result.rowcount or 0) > 0)
        except Exception as exc:
            return Response.error(message=f"SQL delete failed: {exc}")
