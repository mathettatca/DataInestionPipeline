from building_block.domain.value_objects import ProcessingStatus
from data_processing.domain.models.processed_data import ProcessedData


class ProcessingResultMapper:
    @staticmethod
    def to_document(run_id: str, result: ProcessedData) -> dict:
        return {
            "run_id": run_id,
            "file_id": result.file_id,
            "status": result.status.value,
            "errors": result.errors,
            "output_paths": result.metadata.get("output_paths", []),
        }

    @staticmethod
    def from_document(doc: dict) -> dict:
        # Read Model — không build lại ProcessedData (DataFrame không lưu được).
        # Trả dict thô cho View layer aggregate.
        return {
            "run_id": doc["run_id"],
            "file_id": doc["file_id"],
            "status": ProcessingStatus(doc["status"]),
            "errors": doc.get("errors", []),
            "output_paths": doc.get("output_paths", []),
        }
