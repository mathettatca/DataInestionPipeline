from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from building_block.domain.value_objects import ProcessingStatus


@dataclass
class ProcessedData:
    file_id: str
    local_path: str
    status: ProcessingStatus = ProcessingStatus.PENDING
    dataframe: pd.DataFrame | None = None
    errors: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
