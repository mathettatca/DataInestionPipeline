from pydantic_settings import SettingsConfigDict

from building_block.settings.base_setting import AppBaseSetting


class MongoSetting(AppBaseSetting):
    uri: str
    db_name: str

    model_config = SettingsConfigDict(env_prefix="MONGO_", env_file=".env", extra="ignore")
