from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData


class ValidationHandler(BaseProcessingHandler):
    """Đọc file từ local_path, validate schema, đưa DataFrame vào ProcessedData."""

    def _process(self, data: ProcessedData) -> ProcessedData:
        raise NotImplementedError(
            "TODO: load file từ data.local_path -> pandas; validate; gán data.dataframe"
        )
