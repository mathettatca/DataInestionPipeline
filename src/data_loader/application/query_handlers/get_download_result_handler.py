from building_block.domain.response import Response
from data_loader.application.ports.download_result_repository import IDownloadResultRepository
from data_loader.application.queries.get_download_result_query import (
    DownloadResultView,
    GetDownloadResultQuery,
)


class GetDownloadResultQueryHandler:
    def __init__(self, result_repo: IDownloadResultRepository):
        self._result_repo = result_repo

    async def handle(self, query: GetDownloadResultQuery) -> Response[DownloadResultView]:
        resp = await self._result_repo.get_successful(query.run_id)
        if resp.is_error:
            return Response.error(message=resp.message or "Cannot fetch download result")

        view = DownloadResultView(
            run_id=query.run_id,
            files=[
                {"file_id": r.file_id, "local_path": r.local_path}
                for r in (resp.data or [])
            ],
        )
        return Response.ok(data=view)
