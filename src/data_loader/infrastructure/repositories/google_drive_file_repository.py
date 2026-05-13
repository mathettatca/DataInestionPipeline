from building_block.infrastructure.persistence.mongo.base_mongo_repository import (
    BaseMongoRepository,
)
from data_loader.domain.models.google_drive_file import GoogleDriveFile
from data_loader.infrastructure.repositories.mappers.google_drive_file_mapper import (
    GoogleDriveFileMapper,
)


class GoogleDriveFileRepository(BaseMongoRepository[GoogleDriveFile]):
    collection_name = "google_drive_files"
    mapper = GoogleDriveFileMapper
