from building_block.domain.response import Response
from data_processing.application.command_handlers.process_files_handler import (
    ProcessFilesCommandHandler,
)
from data_processing.application.commands.process_files_command import ProcessFilesCommand
from data_processing.application.queries.get_processing_result_query import (
    GetProcessingResultQuery,
    ProcessingResultView,
)
from data_processing.application.query_handlers.get_processing_result_handler import (
    GetProcessingResultQueryHandler,
)


class ProcessingController:
    """Điều phối processing pipeline. Không chứa business logic."""

    def __init__(
        self,
        process_handler: ProcessFilesCommandHandler,
        result_query_handler: GetProcessingResultQueryHandler,
    ):
        self._process_handler = process_handler
        self._result_query_handler = result_query_handler

    async def run(
        self, run_id: str, files: list[dict], execution_date: str
    ) -> Response[None]:
        cmd = ProcessFilesCommand(
            run_id=run_id, files=files, execution_date=execution_date
        )
        return await self._process_handler.handle(cmd)

    async def get_result(self, run_id: str) -> Response[ProcessingResultView]:
        return await self._result_query_handler.handle(
            GetProcessingResultQuery(run_id=run_id)
        )
