from typing import Protocol

from building_block.domain.response import Response
from data_loader.domain.models.base_file_model import BaseFileModel


class IFileRepository(Protocol):
    async def create(self, entity: BaseFileModel) -> Response[BaseFileModel]: ...
    async def get_by_id(self, id: str) -> Response[BaseFileModel | None]: ...
    async def list(
        self, filter: dict | None = None, limit: int = 100, skip: int = 0
    ) -> Response[list[BaseFileModel]]: ...
