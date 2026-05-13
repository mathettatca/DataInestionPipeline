from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DomainEvent:
    occurred_at: datetime


@dataclass(frozen=True)
class FilesDownloaded(DomainEvent):
    run_id: str
    file_count: int


@dataclass(frozen=True)
class ProcessingCompleted(DomainEvent):
    run_id: str
    success_count: int
    failed_count: int
