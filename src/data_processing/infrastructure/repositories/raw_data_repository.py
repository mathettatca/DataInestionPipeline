import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from building_block.domain.response import Response
from data_processing.domain.ports.raw_data_repository import IRawDataRepository


class RawDataRepository(IRawDataRepository):
    """Lưu raw DataFrame xuống PostgreSQL.

    Đây là persistence bespoke (write DataFrame trực tiếp), nên không kế thừa
    BaseSqlRepository — vẫn tuân Repository Pattern qua IRawDataRepository port.
    """

    table_name = "raw_data"

    def __init__(self, session: AsyncSession):
        self._session = session

    async def save(self, file_id: str, df: pd.DataFrame) -> Response[None]:
        if df is None or df.empty:
            return Response.ok(message="Empty dataframe — nothing to save")
        try:
            # Map file_id vào mỗi row
            df_with_meta = df.copy()
            df_with_meta["file_id"] = file_id
            # TODO: dùng SQLAlchemy bulk insert / pandas.to_sql qua connection sync
            raise NotImplementedError(
                "TODO: wire pandas.to_sql qua engine sync hoặc INSERT batch async"
            )
        except NotImplementedError:
            raise
        except Exception as exc:
            return Response.error(message=f"RawData save failed: {exc}")
