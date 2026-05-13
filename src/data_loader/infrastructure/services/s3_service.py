from building_block.settings.s3_setting import S3Setting


class S3Service:
    """Wrapper quanh boto3 S3 client."""

    def __init__(self, setting: S3Setting):
        self._setting = setting

    def head_object(self, bucket: str, key: str) -> dict:
        raise NotImplementedError("TODO: gọi boto3 s3.head_object(...)")

    def download_fileobj(self, bucket: str, key: str, dest_path: str) -> None:
        raise NotImplementedError("TODO: gọi boto3 s3.download_file(...)")
