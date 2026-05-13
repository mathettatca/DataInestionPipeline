from dataclasses import dataclass

from building_block.domain.value_objects import FileDownloadStatus


@dataclass
class DownloadResponse:
    file_id: str
    local_path: str
    file_download_status: FileDownloadStatus
    error: str | None = None
