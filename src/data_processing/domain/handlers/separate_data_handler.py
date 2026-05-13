from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData
from data_processing.domain.ports.raw_data_repository import IRawDataRepository


class SeparateDataHandler(BaseProcessingHandler):
    """Tách raw data sang storage riêng. Nhận IRawDataRepository qua constructor."""

    def __init__(self, raw_data_repo: IRawDataRepository):
        super().__init__()
        self._raw_data_repo = raw_data_repo

    def _process(self, data: ProcessedData) -> ProcessedData:
        raise NotImplementedError(
            "TODO: tách phần raw sang raw_data_repo.save(file_id, df); "
            "trả lại ProcessedData đã được tỉa cho bước sau"
        )
