from building_block.domain.value_objects import FileDownloadStatus
from data_loader.domain.models.download_response import DownloadResponse


class DownloadResultMapper:
    @staticmethod
    def to_document(run_id: str, response: DownloadResponse) -> dict:
        return {
            "run_id": run_id,
            "file_id": response.file_id,
            "local_path": response.local_path,
            "status": response.file_download_status.value,
            "error": response.error,
        }

    @staticmethod
    def from_document(doc: dict) -> DownloadResponse:
        return DownloadResponse(
            file_id=doc["file_id"],
            local_path=doc["local_path"],
            file_download_status=FileDownloadStatus(doc["status"]),
            error=doc.get("error"),
        )
