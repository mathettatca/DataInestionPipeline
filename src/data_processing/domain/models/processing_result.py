from dataclasses import dataclass, field

from building_block.domain.value_objects import ProcessingStatus


@dataclass
class ProcessingResult:
    run_id: str
    file_id: str
    status: ProcessingStatus
    output_paths: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
