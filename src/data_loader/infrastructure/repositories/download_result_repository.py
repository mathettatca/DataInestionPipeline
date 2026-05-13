from building_block.domain.response import Response
from building_block.domain.value_objects import FileDownloadStatus
from building_block.infrastructure.persistence.mongo.client import MongoDBClient
from data_loader.application.ports.download_result_repository import IDownloadResultRepository
from data_loader.domain.models.download_response import DownloadResponse
from data_loader.infrastructure.repositories.mappers.download_result_mapper import (
    DownloadResultMapper,
)


class DownloadResultRepository(IDownloadResultRepository):
    """Lưu/đọc kết quả download. Không kế thừa BaseMongoRepository vì có method bespoke
    (`save_batch`, `get_successful`) — vẫn theo Repository Pattern qua port.
    """

    collection_name = "download_results"

    def __init__(self, client: MongoDBClient):
        self._collection = client.db[self.collection_name]

    async def save_batch(
        self, run_id: str, responses: list[DownloadResponse]
    ) -> Response[None]:
        if not responses:
            return Response.ok(message="No responses to save")
        try:
            docs = [DownloadResultMapper.to_document(run_id, r) for r in responses]
            await self._collection.insert_many(docs)
            return Response.ok(message=f"Saved {len(docs)} download results")
        except Exception as exc:
            return Response.error(message=f"Mongo save_batch failed: {exc}")

    async def get_successful(self, run_id: str) -> Response[list[DownloadResponse]]:
        try:
            cursor = self._collection.find(
                {"run_id": run_id, "status": FileDownloadStatus.SUCCESS.value}
            )
            docs = await cursor.to_list(length=None)
            return Response.ok(data=[DownloadResultMapper.from_document(d) for d in docs])
        except Exception as exc:
            return Response.error(message=f"Mongo get_successful failed: {exc}")
