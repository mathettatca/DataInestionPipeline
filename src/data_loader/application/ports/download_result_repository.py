from typing import Protocol

from building_block.domain.response import Response
from data_loader.domain.models.download_response import DownloadResponse


class IDownloadResultRepository(Protocol):
    async def save_batch(
        self, run_id: str, responses: list[DownloadResponse]
    ) -> Response[None]: ...

    async def get_successful(self, run_id: str) -> Response[list[DownloadResponse]]: ...
