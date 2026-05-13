from dataclasses import dataclass

from building_block.domain.value_objects import FileSource


@dataclass
class BaseFileModel:
    """Domain entity gốc cho mọi loại file. Domain thuần — không có mapping logic."""

    file_id: str
    name: str
    original: FileSource
