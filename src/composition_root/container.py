from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from building_block.domain.response import Response
from building_block.domain.value_objects import FileSource
from building_block.infrastructure.persistence.mongo.client import MongoDBClient
from building_block.settings.google_drive_setting import GoogleDriveSetting
from building_block.settings.mongo_setting import MongoSetting
from building_block.settings.s3_setting import S3Setting

from data_loader.application.command_handlers.load_files_handler import LoadFilesCommandHandler
from data_loader.application.query_handlers.get_download_result_handler import (
    GetDownloadResultQueryHandler,
)
from data_loader.controller.loader_controller import LoaderController
from data_loader.domain.services.file_dispatcher import FileDispatcher
from data_loader.infrastructure.downloaders.api_downloader import ApiDownloader
from data_loader.infrastructure.downloaders.google_drive_downloader import GoogleDriveDownloader
from data_loader.infrastructure.downloaders.s3_downloader import S3Downloader
from data_loader.infrastructure.repositories.download_result_repository import (
    DownloadResultRepository,
)
from data_loader.infrastructure.repositories.google_drive_file_repository import (
    GoogleDriveFileRepository,
)
from data_loader.infrastructure.services.google_drive_service import GoogleDriveService
from data_loader.infrastructure.services.http_api_service import HTTPAPIService
from data_loader.infrastructure.services.s3_service import S3Service

from data_processing.application.command_handlers.process_files_handler import (
    ProcessFilesCommandHandler,
)
from data_processing.application.pipeline_factory.hscode_pipeline_factory import (
    ExportConfig,
    build_hscode_pipeline,
)
from data_processing.application.query_handlers.get_processing_result_handler import (
    GetProcessingResultQueryHandler,
)
from data_processing.controller.processing_controller import ProcessingController
from data_processing.infrastructure.repositories.processing_result_repository import (
    ProcessingResultRepository,
)
from data_processing.infrastructure.repositories.raw_data_repository import RawDataRepository


def build_loader_controller(mongo: MongoDBClient) -> LoaderController:
    gd_setting = GoogleDriveSetting()

    dispatcher = FileDispatcher()
    dispatcher.register(
        FileSource.GOOGLE_DRIVE,
        GoogleDriveDownloader(
            service=GoogleDriveService(gd_setting),
            repo=GoogleDriveFileRepository(mongo),
        ),
    )
    dispatcher.register(FileSource.S3, S3Downloader(service=S3Service(S3Setting())))
    dispatcher.register(FileSource.API, ApiDownloader(service=HTTPAPIService()))

    result_repo = DownloadResultRepository(mongo)
    load_handler = LoadFilesCommandHandler(dispatcher=dispatcher, result_repo=result_repo)
    result_query_handler = GetDownloadResultQueryHandler(result_repo=result_repo)

    return LoaderController(
        load_handler=load_handler,
        result_query_handler=result_query_handler,
    )


def build_processing_controller(
    mongo: MongoDBClient, sql_session: AsyncSession
) -> ProcessingController:
    raw_data_repo = RawDataRepository(sql_session)
    export_config = ExportConfig(
        export_dir=Path("output/export"),
        count_threshold=10,
        count_column="buyer_count",
    )
    pipeline = build_hscode_pipeline(
        raw_data_repo=raw_data_repo, export_config=export_config
    )

    result_repo = ProcessingResultRepository(mongo)
    process_handler = ProcessFilesCommandHandler(pipeline=pipeline, result_repo=result_repo)
    result_query_handler = GetProcessingResultQueryHandler(result_repo=result_repo)

    return ProcessingController(
        process_handler=process_handler,
        result_query_handler=result_query_handler,
    )


async def run_full_pipeline(
    run_id: str,
    execution_date: str,
    source: str,
    dest_path: str,
    sql_session: AsyncSession,
    **kwargs,
) -> Response[None]:
    """Entry point cho Airflow DAG hoặc script CLI.

    Flow: load (Command) -> query successful files -> process (Command).
    """
    mongo = MongoDBClient(MongoSetting())

    loader_ctrl = build_loader_controller(mongo)
    processing_ctrl = build_processing_controller(mongo, sql_session)

    # Step 1: Load
    load_resp = await loader_ctrl.run(
        run_id=run_id, source=source, dest_path=dest_path, **kwargs
    )
    if load_resp.is_error:
        return Response.error(message=f"Load step failed: {load_resp.message}")

    # Step 2: Query successful files
    result_resp = await loader_ctrl.get_result(run_id=run_id)
    if result_resp.is_error or result_resp.data is None:
        return Response.error(
            message=f"Cannot fetch loader result: {result_resp.message}"
        )

    # Step 3: Process
    return await processing_ctrl.run(
        run_id=run_id,
        files=result_resp.data.files,
        execution_date=execution_date,
    )
