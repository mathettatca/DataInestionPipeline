from dataclasses import dataclass, field


@dataclass(frozen=True)
class GetDownloadResultQuery:
    run_id: str


@dataclass(frozen=True)
class DownloadResultView:
    run_id: str
    files: list[dict] = field(default_factory=list)
