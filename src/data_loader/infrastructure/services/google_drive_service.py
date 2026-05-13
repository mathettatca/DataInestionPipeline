from building_block.settings.google_drive_setting import GoogleDriveSetting


class GoogleDriveService:
    """Wrapper quanh Google Drive API. Concrete implementation cần google-api-python-client."""

    def __init__(self, setting: GoogleDriveSetting):
        self._setting = setting

    def get_file_metadata(self, file_id: str) -> dict:
        raise NotImplementedError("TODO: gọi Drive API files.get(...)")

    def download_file(self, file_id: str, dest_path: str) -> str:
        raise NotImplementedError("TODO: gọi Drive API files.get_media(...)")
