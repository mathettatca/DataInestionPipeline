from dataclasses import dataclass, field

from building_block.domain.value_objects import FileSource


@dataclass(frozen=True)
class LoadFilesCommand:
    run_id: str
    source: FileSource
    dest_path: str
    kwargs: dict = field(default_factory=dict)
