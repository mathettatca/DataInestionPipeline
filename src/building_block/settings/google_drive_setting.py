from pydantic_settings import SettingsConfigDict

from building_block.settings.base_setting import AppBaseSetting


class GoogleDriveSetting(AppBaseSetting):
    credentials_path: str
    token_path: str

    model_config = SettingsConfigDict(
        env_prefix="GOOGLE_DRIVE_", env_file=".env", extra="ignore"
    )
