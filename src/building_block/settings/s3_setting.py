from pydantic_settings import SettingsConfigDict

from building_block.settings.base_setting import AppBaseSetting


class S3Setting(AppBaseSetting):
    region: str
    access_key_id: str
    secret_access_key: str
    bucket: str

    model_config = SettingsConfigDict(env_prefix="S3_", env_file=".env", extra="ignore")
