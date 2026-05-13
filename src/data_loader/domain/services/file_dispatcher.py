from building_block.domain.value_objects import FileSource
from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse
from data_loader.domain.ports.downloader import IDownloader


class FileDispatcher:
    """Routing engine — chỉ biết Port, không biết concrete Downloader.

    Việc đăng ký các concrete Downloader xảy ra trong composition_root, KHÔNG ở đây.
    """

    def __init__(self):
        self._registry: dict[FileSource, IDownloader] = {}

    def register(self, source: FileSource, downloader: IDownloader) -> None:
        self._registry[source] = downloader

    def get_file_info(self, source: FileSource, **kwargs) -> BaseFileModel:
        if source not in self._registry:
            raise KeyError(f"Không có downloader đăng ký cho source={source}")
        return self._registry[source].get_file_info(**kwargs)

    def download(
        self, file: BaseFileModel, dest_path: str, **kwargs
    ) -> list[DownloadResponse]:
        if file.original not in self._registry:
            raise KeyError(f"Không có downloader đăng ký cho source={file.original}")
        return self._registry[file.original].download(file, dest_path, **kwargs)
