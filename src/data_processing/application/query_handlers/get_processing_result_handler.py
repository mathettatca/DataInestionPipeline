from building_block.domain.response import Response
from data_processing.application.ports.processing_result_repository import (
    IProcessingResultRepository,
)
from data_processing.application.queries.get_processing_result_query import (
    GetProcessingResultQuery,
    ProcessingResultView,
)


class GetProcessingResultQueryHandler:
    def __init__(self, result_repo: IProcessingResultRepository):
        self._result_repo = result_repo

    async def handle(
        self, query: GetProcessingResultQuery
    ) -> Response[ProcessingResultView]:
        return await self._result_repo.get_view(query.run_id)
