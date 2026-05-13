from dataclasses import dataclass, field

from building_block.domain.value_objects import FileSource
from data_loader.domain.models.base_file_model import BaseFileModel


@dataclass
class ApiFile(BaseFileModel):
    url: str = ""
    method: str = "GET"
    headers: dict = field(default_factory=dict)
    original: FileSource = field(default=FileSource.API)
