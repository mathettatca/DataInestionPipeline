from dataclasses import dataclass, field

from building_block.domain.value_objects import FileSource
from data_loader.domain.models.base_file_model import BaseFileModel


@dataclass
class S3File(BaseFileModel):
    bucket: str = ""
    key: str = ""
    original: FileSource = field(default=FileSource.S3)
