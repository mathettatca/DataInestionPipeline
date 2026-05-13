from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from building_block.settings.postgres_setting import PostgresSetting


def build_engine(setting: PostgresSetting) -> AsyncEngine:
    return create_async_engine(setting.dsn, echo=setting.echo, pool_pre_ping=True)


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
