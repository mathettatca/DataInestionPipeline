from building_block.domain.response import Response
from building_block.domain.value_objects import FileDownloadStatus
from data_loader.application.commands.load_files_command import LoadFilesCommand
from data_loader.application.ports.download_result_repository import IDownloadResultRepository
from data_loader.domain.services.file_dispatcher import FileDispatcher


class LoadFilesCommandHandler:
    def __init__(
        self,
        dispatcher: FileDispatcher,
        result_repo: IDownloadResultRepository,
    ):
        self._dispatcher = dispatcher
        self._result_repo = result_repo

    async def handle(self, command: LoadFilesCommand) -> Response[None]:
        try:
            file_info = self._dispatcher.get_file_info(command.source, **command.kwargs)
            responses = self._dispatcher.download(file_info, command.dest_path)
        except Exception as exc:
            return Response.error(message=f"Download failed: {exc}")

        successful = [
            r for r in responses if r.file_download_status == FileDownloadStatus.SUCCESS
        ]
        save_resp = await self._result_repo.save_batch(command.run_id, successful)
        if save_resp.is_error:
            return Response.error(message=f"Save failed: {save_resp.message}")

        return Response.ok(message=f"Loaded {len(successful)}/{len(responses)} files")
