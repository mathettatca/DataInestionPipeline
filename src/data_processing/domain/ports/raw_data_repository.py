from typing import Protocol

import pandas as pd

from building_block.domain.response import Response


class IRawDataRepository(Protocol):
    async def save(self, file_id: str, df: pd.DataFrame) -> Response[None]: ...
