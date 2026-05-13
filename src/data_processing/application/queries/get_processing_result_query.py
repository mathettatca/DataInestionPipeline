from dataclasses import dataclass, field


@dataclass(frozen=True)
class GetProcessingResultQuery:
    run_id: str


@dataclass(frozen=True)
class ProcessingResultView:
    run_id: str
    total: int = 0
    success: int = 0
    failed: int = 0
    files: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
