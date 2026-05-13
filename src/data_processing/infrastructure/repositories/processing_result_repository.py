from building_block.domain.response import Response
from building_block.domain.value_objects import ProcessingStatus
from building_block.infrastructure.persistence.mongo.client import MongoDBClient
from data_processing.application.ports.processing_result_repository import (
    IProcessingResultRepository,
)
from data_processing.application.queries.get_processing_result_query import ProcessingResultView
from data_processing.domain.models.processed_data import ProcessedData
from data_processing.infrastructure.repositories.mappers.processing_result_mapper import (
    ProcessingResultMapper,
)


class ProcessingResultRepository(IProcessingResultRepository):
    """Lưu/đọc kết quả processing trên MongoDB."""

    collection_name = "processing_results"

    def __init__(self, client: MongoDBClient):
        self._collection = client.db[self.collection_name]

    async def save(self, run_id: str, result: ProcessedData) -> Response[None]:
        try:
            doc = ProcessingResultMapper.to_document(run_id, result)
            await self._collection.insert_one(doc)
            return Response.ok()
        except Exception as exc:
            return Response.error(message=f"ProcessingResult save failed: {exc}")

    async def get_view(self, run_id: str) -> Response[ProcessingResultView]:
        try:
            cursor = self._collection.find({"run_id": run_id})
            docs = await cursor.to_list(length=None)
            rows = [ProcessingResultMapper.from_document(d) for d in docs]

            success = sum(1 for r in rows if r["status"] == ProcessingStatus.SUCCESS)
            failed = sum(1 for r in rows if r["status"] == ProcessingStatus.FAILED)
            errors = [e for r in rows for e in r["errors"]]
            files = [
                {"file_id": r["file_id"], "output_paths": r["output_paths"]} for r in rows
            ]

            view = ProcessingResultView(
                run_id=run_id,
                total=len(rows),
                success=success,
                failed=failed,
                files=files,
                errors=errors,
            )
            return Response.ok(data=view)
        except Exception as exc:
            return Response.error(message=f"ProcessingResult get_view failed: {exc}")
