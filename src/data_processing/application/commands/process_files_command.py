from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessFilesCommand:
    run_id: str
    files: list[dict]  # [{"file_id": str, "local_path": str}]
    execution_date: str
