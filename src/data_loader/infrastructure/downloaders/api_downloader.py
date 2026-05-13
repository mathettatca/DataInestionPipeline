from data_loader.domain.models.api_file import ApiFile
from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse
from data_loader.infrastructure.services.http_api_service import HTTPAPIService


class ApiDownloader:
    """Concrete IDownloader cho HTTP API source."""

    def __init__(self, service: HTTPAPIService):
        self._service = service

    def get_file_info(self, **kwargs) -> ApiFile:
        raise NotImplementedError(
            "TODO: build ApiFile từ kwargs (url, method, headers, …)"
        )

    def download(
        self, file: BaseFileModel, dest_path: str, **kwargs
    ) -> list[DownloadResponse]:
        raise NotImplementedError(
            "TODO: gọi service.fetch(...) và lưu kết quả vào dest_path"
        )
