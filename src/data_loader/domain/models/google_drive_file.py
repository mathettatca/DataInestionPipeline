from dataclasses import dataclass, field

from building_block.domain.value_objects import FileSource
from data_loader.domain.models.base_file_model import BaseFileModel


@dataclass
class GoogleDriveFile(BaseFileModel):
    drive_file_id: str = ""
    mime_type: str = ""
    original: FileSource = field(default=FileSource.GOOGLE_DRIVE)
