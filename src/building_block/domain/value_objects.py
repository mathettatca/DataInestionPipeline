from enum import Enum


class FileSource(str, Enum):
    GOOGLE_DRIVE = "google_drive"
    S3 = "s3"
    API = "api"


class FileDownloadStatus(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    SUCCESS = "success"
    FAILED = "failed"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
