from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData


class GroupByBuyerByAddressHandler(BaseProcessingHandler):
    """Group dữ liệu theo (buyer, address) và đếm số xuất hiện."""

    def _process(self, data: ProcessedData) -> ProcessedData:
        raise NotImplementedError(
            "TODO: groupby([buyer, address]) trên data.dataframe, sinh count_column"
        )
