from building_block.domain.response import Response
from data_processing.application.commands.process_files_command import ProcessFilesCommand
from data_processing.application.ports.processing_result_repository import (
    IProcessingResultRepository,
)
from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData


class ProcessFilesCommandHandler:
    def __init__(
        self,
        pipeline: BaseProcessingHandler,
        result_repo: IProcessingResultRepository,
    ):
        self._pipeline = pipeline
        self._result_repo = result_repo

    async def handle(self, command: ProcessFilesCommand) -> Response[None]:
        try:
            for file in command.files:
                data = ProcessedData(
                    file_id=file["file_id"],
                    local_path=file["local_path"],
                )
                result = self._pipeline.handle(data)
                save_resp = await self._result_repo.save(command.run_id, result)
                if save_resp.is_error:
                    return Response.error(
                        message=f"Save result failed: {save_resp.message}"
                    )
        except Exception as exc:
            return Response.error(message=f"Processing failed: {exc}")

        return Response.ok(message=f"Processed {len(command.files)} files")
