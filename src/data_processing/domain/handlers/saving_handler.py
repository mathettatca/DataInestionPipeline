from pathlib import Path

from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData


class SavingHandler(BaseProcessingHandler):
    """Bước cuối chain — xuất file ra `export_dir` khi count vượt ngưỡng."""

    def __init__(self, export_dir: Path, count_threshold: int, count_column: str):
        super().__init__()
        self._export_dir = export_dir
        self._count_threshold = count_threshold
        self._count_column = count_column

    def _process(self, data: ProcessedData) -> ProcessedData:
        raise NotImplementedError(
            "TODO: lọc data.dataframe theo count_threshold trên count_column; "
            "ghi file ra export_dir; cập nhật data.metadata['output_paths']"
        )
