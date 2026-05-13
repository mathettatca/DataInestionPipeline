from typing import Protocol

from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse


class IDownloader(Protocol):
    def get_file_info(self, **kwargs) -> BaseFileModel: ...

    def download(
        self, file: BaseFileModel, dest_path: str, **kwargs
    ) -> list[DownloadResponse]: ...
