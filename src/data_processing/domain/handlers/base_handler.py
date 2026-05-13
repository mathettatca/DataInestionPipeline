from abc import ABC, abstractmethod
from typing import Optional

from data_processing.domain.models.processed_data import ProcessedData


class BaseProcessingHandler(ABC):
    """Chain of Responsibility base — mỗi handler xử lý ProcessedData rồi chuyển bước sau."""

    def __init__(self):
        self._next: Optional["BaseProcessingHandler"] = None

    def set_next(self, handler: "BaseProcessingHandler") -> "BaseProcessingHandler":
        self._next = handler
        return handler

    @abstractmethod
    def _process(self, data: ProcessedData) -> ProcessedData: ...

    def handle(self, data: ProcessedData) -> ProcessedData:
        result = self._process(data)
        if self._next is not None:
            return self._next.handle(result)
        return result
