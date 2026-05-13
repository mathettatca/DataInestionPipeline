from data_loader.domain.models.google_drive_file import GoogleDriveFile


class GoogleDriveFileMapper:
    @staticmethod
    def to_document(file: GoogleDriveFile) -> dict:
        return {
            "_id": file.file_id,
            "name": file.name,
            "drive_file_id": file.drive_file_id,
            "mime_type": file.mime_type,
        }

    @staticmethod
    def from_document(doc: dict) -> GoogleDriveFile:
        return GoogleDriveFile(
            file_id=doc["_id"],
            name=doc["name"],
            drive_file_id=doc["drive_file_id"],
            mime_type=doc["mime_type"],
        )
