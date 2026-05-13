from motor.motor_asyncio import AsyncIOMotorClient

from building_block.settings.mongo_setting import MongoSetting


class MongoDBClient:
    """Injectable MongoDB client — không dùng global singleton."""

    def __init__(self, setting: MongoSetting):
        self._setting = setting
        self._client = AsyncIOMotorClient(setting.uri)

    @property
    def db(self):
        return self._client[self._setting.db_name]

    async def close(self) -> None:
        self._client.close()
