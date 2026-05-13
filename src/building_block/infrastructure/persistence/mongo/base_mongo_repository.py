from typing import ClassVar, Generic, TypeVar

from building_block.domain.response import Response
from building_block.infrastructure.persistence.base_repository import BaseRepository
from building_block.infrastructure.persistence.mongo.client import MongoDBClient

T = TypeVar("T")


class BaseMongoRepository(BaseRepository[T], Generic[T]):
    """Concrete repository cho MongoDB.

    Subclass chỉ cần khai báo:
      - `collection_name` (str)
      - `mapper` (class có 2 static method: `to_document(entity) -> dict`,
                  `from_document(doc) -> entity`)
    """

    collection_name: ClassVar[str] = ""
    mapper: ClassVar[type] = None  # type: ignore[assignment]

    def __init__(self, client: MongoDBClient):
        if not self.collection_name:
            raise ValueError(f"{type(self).__name__} thiếu `collection_name`")
        if self.mapper is None:
            raise ValueError(f"{type(self).__name__} thiếu `mapper`")
        self._collection = client.db[self.collection_name]

    async def create(self, entity: T) -> Response[T]:
        try:
            doc = self.mapper.to_document(entity)
            await self._collection.insert_one(doc)
            return Response.ok(data=entity)
        except Exception as exc:
            return Response.error(message=f"Mongo create failed: {exc}")

    async def get_by_id(self, id: str) -> Response[T | None]:
        try:
            doc = await self._collection.find_one({"_id": id})
            if doc is None:
                return Response.ok(data=None, message="Not found")
            return Response.ok(data=self.mapper.from_document(doc))
        except Exception as exc:
            return Response.error(message=f"Mongo get_by_id failed: {exc}")

    async def list(
        self,
        filter: dict | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> Response[list[T]]:
        try:
            cursor = self._collection.find(filter or {}).skip(skip).limit(limit)
            docs = await cursor.to_list(length=limit)
            return Response.ok(data=[self.mapper.from_document(d) for d in docs])
        except Exception as exc:
            return Response.error(message=f"Mongo list failed: {exc}")

    async def update(self, id: str, patch: dict) -> Response[T]:
        try:
            result = await self._collection.find_one_and_update(
                {"_id": id}, {"$set": patch}, return_document=True
            )
            if result is None:
                return Response.error(message=f"Not found: {id}")
            return Response.ok(data=self.mapper.from_document(result))
        except Exception as exc:
            return Response.error(message=f"Mongo update failed: {exc}")

    async def delete(self, id: str) -> Response[bool]:
        try:
            result = await self._collection.delete_one({"_id": id})
            return Response.ok(data=result.deleted_count > 0)
        except Exception as exc:
            return Response.error(message=f"Mongo delete failed: {exc}")
