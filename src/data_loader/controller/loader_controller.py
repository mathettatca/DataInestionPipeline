from building_block.domain.response import Response
from building_block.domain.value_objects import FileSource
from data_loader.application.command_handlers.load_files_handler import LoadFilesCommandHandler
from data_loader.application.commands.load_files_command import LoadFilesCommand
from data_loader.application.queries.get_download_result_query import (
    DownloadResultView,
    GetDownloadResultQuery,
)
from data_loader.application.query_handlers.get_download_result_handler import (
    GetDownloadResultQueryHandler,
)


class LoaderController:
    """Điều phối loader pipeline. Không chứa business logic."""

    def __init__(
        self,
        load_handler: LoadFilesCommandHandler,
        result_query_handler: GetDownloadResultQueryHandler,
    ):
        self._load_handler = load_handler
        self._result_query_handler = result_query_handler

    async def run(
        self, run_id: str, source: str, dest_path: str, **kwargs
    ) -> Response[None]:
        command = LoadFilesCommand(
            run_id=run_id,
            source=FileSource(source),
            dest_path=dest_path,
            kwargs=kwargs,
        )
        return await self._load_handler.handle(command)

    async def get_result(self, run_id: str) -> Response[DownloadResultView]:
        return await self._result_query_handler.handle(
            GetDownloadResultQuery(run_id=run_id)
        )
