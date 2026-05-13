from pydantic_settings import SettingsConfigDict

from building_block.settings.base_setting import AppBaseSetting


class PostgresSetting(AppBaseSetting):
    dsn: str
    echo: bool = False

    model_config = SettingsConfigDict(env_prefix="POSTGRES_", env_file=".env", extra="ignore")
