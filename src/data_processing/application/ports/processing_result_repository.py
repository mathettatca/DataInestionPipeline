from typing import Protocol

from building_block.domain.response import Response
from data_processing.application.queries.get_processing_result_query import ProcessingResultView
from data_processing.domain.models.processed_data import ProcessedData


class IProcessingResultRepository(Protocol):
    async def save(self, run_id: str, result: ProcessedData) -> Response[None]: ...
    async def get_view(self, run_id: str) -> Response[ProcessingResultView]: ...
