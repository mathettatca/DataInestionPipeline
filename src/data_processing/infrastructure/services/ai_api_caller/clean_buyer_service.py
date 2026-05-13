from building_block.settings.google_ai_studio_setting import GoogleAIStudioSetting


class CleanBuyerService:
    """Gọi LLM (Google AI Studio) để chuẩn hoá tên buyer."""

    def __init__(self, setting: GoogleAIStudioSetting):
        self._setting = setting

    def clean(self, raw_buyer_names: list[str]) -> list[str]:
        raise NotImplementedError(
            "TODO: gọi Google AI Studio generateContent với prompt chuẩn hoá buyer"
        )
