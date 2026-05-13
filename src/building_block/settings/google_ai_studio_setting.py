from pydantic_settings import SettingsConfigDict

from building_block.settings.base_setting import AppBaseSetting


class GoogleAIStudioSetting(AppBaseSetting):
    api_key: str

    model_config = SettingsConfigDict(
        env_prefix="GOOGLE_AI_STUDIO_", env_file=".env", extra="ignore"
    )
