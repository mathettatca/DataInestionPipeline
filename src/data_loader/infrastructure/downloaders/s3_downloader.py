from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse
from data_loader.domain.models.s3_file import S3File
from data_loader.infrastructure.services.s3_service import S3Service


class S3Downloader:
    """Concrete IDownloader cho S3."""

    def __init__(self, service: S3Service):
        self._service = service

    def get_file_info(self, **kwargs) -> S3File:
        raise NotImplementedError(
            "TODO: gọi service.head_object(bucket, key) và build S3File"
        )

    def download(
        self, file: BaseFileModel, dest_path: str, **kwargs
    ) -> list[DownloadResponse]:
        raise NotImplementedError(
            "TODO: gọi service.download_fileobj(...) lưu vào dest_path"
        )
