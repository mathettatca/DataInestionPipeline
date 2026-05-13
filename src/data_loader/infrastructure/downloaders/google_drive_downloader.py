from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse
from data_loader.domain.models.google_drive_file import GoogleDriveFile
from data_loader.infrastructure.repositories.google_drive_file_repository import (
    GoogleDriveFileRepository,
)
from data_loader.infrastructure.services.google_drive_service import GoogleDriveService


class GoogleDriveDownloader:
    """Concrete IDownloader cho Google Drive."""

    def __init__(self, service: GoogleDriveService, repo: GoogleDriveFileRepository):
        self._service = service
        self._repo = repo

    def get_file_info(self, **kwargs) -> GoogleDriveFile:
        raise NotImplementedError(
            "TODO: gọi service.get_file_metadata(...) và build GoogleDriveFile"
        )

    def download(
        self, file: BaseFileModel, dest_path: str, **kwargs
    ) -> list[DownloadResponse]:
        raise NotImplementedError(
            "TODO: gọi service.download_file(...) lưu vào dest_path, trả list DownloadResponse"
        )
