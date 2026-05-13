# Refactor Guide: Clean Architecture + CQRS
> Tài liệu này dành cho agent/developer thực hiện refactor hệ thống `STSDataIngestion`.
> Đọc kỹ phần lý thuyết trước, sau đó làm theo từng bước trong phần thực thi.

---

## Mục lục

1. [Clean Architecture là gì?](#1-clean-architecture-là-gì)
2. [CQRS là gì?](#2-cqrs-là-gì)
3. [Chẩn đoán vấn đề hiện tại](#3-chẩn-đoán-vấn-đề-hiện-tại)
4. [Cấu trúc thư mục mới](#4-cấu-trúc-thư-mục-mới)
5. [Quy ước đặt tên và phân chia layer](#5-quy-ước-đặt-tên-và-phân-chia-layer)
6. [Hướng dẫn refactor từng module](#6-hướng-dẫn-refactor-từng-module)
7. [Composition Root](#7-composition-root)
8. [Thứ tự thực hiện](#8-thứ-tự-thực-hiện)
9. [Checklist xác nhận](#9-checklist-xác-nhận)

---

## 1. Clean Architecture là gì?

### Định nghĩa

Clean Architecture (Robert C. Martin) là một triết lý thiết kế phần mềm nhằm **tách biệt các mối quan tâm (separation of concerns)** thông qua các layer đồng tâm, trong đó **luồng phụ thuộc (dependency) chỉ được phép đi từ ngoài vào trong** — tức là layer ngoài biết layer trong, nhưng layer trong **không bao giờ được biết** layer ngoài tồn tại.

### Các layer từ trong ra ngoài

```
┌─────────────────────────────────────────┐
│           Infrastructure                │  ← Framework, DB, HTTP, File I/O
│  ┌───────────────────────────────────┐  │
│  │          Application              │  │  ← Use cases, Commands, Queries
│  │  ┌─────────────────────────────┐  │  │
│  │  │          Domain             │  │  │  ← Entity, Value Object, Port (Interface)
│  │  └─────────────────────────────┘  │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

| Layer | Trách nhiệm | Được phép biết |
|---|---|---|
| **Domain** | Entity, Value Object, Port interface, Domain logic thuần | Không biết ai cả |
| **Application** | Orchestrate use case, Command/Query handler | Biết Domain |
| **Infrastructure** | Implement Port: DB, HTTP, File | Biết Application + Domain |

### Dependency Rule — Quy tắc tối thượng

> **Dependency chỉ đi vào trong. Không bao giờ đi ra ngoài.**

- `Infrastructure` → `Application` → `Domain` ✅
- `Domain` → `Infrastructure` ❌ **Vi phạm nghiêm trọng**
- `Domain` → `Application` ❌ **Vi phạm nghiêm trọng**

### Port & Adapter (Hexagonal)

Clean Architecture thường kết hợp với Hexagonal Architecture thông qua khái niệm **Port** và **Adapter**:

- **Port** = Interface được định nghĩa ở **Domain** hoặc **Application**, mô tả *khả năng* cần thiết (ví dụ: `IFileRepository`, `IDownloader`).
- **Adapter** = Implementation cụ thể ở **Infrastructure** (ví dụ: `MongoFileRepository`, `GoogleDriveDownloader`).

Domain/Application không bao giờ import Adapter. Chúng chỉ nói chuyện qua Port.

### Ví dụ áp dụng vào hệ thống này

```python
# ✅ ĐÚNG — Domain định nghĩa Port
# data_loader/domain/ports/downloader.py
class IDownloader(Protocol):
    def download(self, file: BaseFileModel, dest_path: str) -> list[DownloadResponse]: ...

# ✅ ĐÚNG — Infrastructure implement Port
# data_loader/infrastructure/downloaders/google_drive_downloader.py
class GoogleDriveDownloader:
    def download(self, file: GoogleDriveFile, dest_path: str) -> list[DownloadResponse]:
        ...  # Dùng GoogleDriveService cụ thể

# ❌ SAI — Domain import concrete implementation
# data_loader/domain/services/file_dispatcher.py
from data_loader.application.downloaders.google_drive_downloader import GoogleDriveDownloader  # BUG
```

---

## 2. CQRS là gì?

### Định nghĩa

**CQRS (Command Query Responsibility Segregation)** là pattern tách biệt hoàn toàn hai loại thao tác:

| Loại | Tên | Mục đích | Trả về |
|---|---|---|---|
| **Write** | Command | Thay đổi trạng thái hệ thống (side-effect) | `None` hoặc ID |
| **Read** | Query | Đọc trạng thái, không thay đổi gì | Data / View Model |

### Nguyên tắc cốt lõi

> **Một hàm hoặc là thay đổi trạng thái, hoặc là trả về dữ liệu — không bao giờ cả hai.**

### Cấu trúc Command

```python
# 1. Command object — mô tả ý định
@dataclass
class LoadFilesCommand:
    run_id: str
    source: FileSource
    dest_path: str
    kwargs: dict

# 2. Command Handler — thực thi, không trả data
class LoadFilesCommandHandler:
    def handle(self, command: LoadFilesCommand) -> None:
        # Download files, lưu kết quả vào repo
        # KHÔNG return data ra ngoài
        ...
```

### Cấu trúc Query

```python
# 1. Query object — mô tả câu hỏi
@dataclass
class GetIngestionStatusQuery:
    run_id: str

# 2. View Model — Read Model tách biệt khỏi Domain Model
@dataclass
class IngestionStatusView:
    run_id: str
    status: str
    files_total: int
    files_done: int
    files_failed: int

# 3. Query Handler — đọc, không có side-effect
class GetIngestionStatusQueryHandler:
    def handle(self, query: GetIngestionStatusQuery) -> IngestionStatusView:
        return self._read_repo.get_status(query.run_id)
```

### Lợi ích trong hệ thống này

Hiện tại `ingest_pipeline()` và `run_data_processing()` vừa trigger download/processing (Command), vừa trả về `dict` trạng thái (Query) — vi phạm CQRS. Sau refactor:

- **Airflow DAG** gọi `LoadFilesCommandHandler.handle(cmd)` — không nhận gì về.
- **Monitoring/Logging** gọi `GetProcessingResultQueryHandler.handle(query)` — chỉ đọc.
- Hai luồng hoàn toàn tách biệt, có thể scale, test, và thay thế độc lập.

---

## 3. Chẩn đoán vấn đề hiện tại

### Vi phạm Dependency Rule

| Vị trí | Vấn đề | Mức độ |
|---|---|---|
| `data_loader/domain/services/file_dispatcher.py` | Import concrete downloader từ `application` layer | 🔴 Nghiêm trọng |
| `BaseFileModel._to_doc()` / `._to_model()` | Domain entity biết về MongoDB document format | 🔴 Nghiêm trọng |
| `SeperateDataHandler` inject `RawDataService` trực tiếp | Handler chain làm việc của output port | 🟡 Trung bình |
| `shared` chứa cả domain model lẫn infrastructure | God Package, không có boundary rõ ràng | 🟡 Trung bình |

### Vi phạm CQRS

| Vị trí | Vấn đề |
|---|---|
| `ingest_pipeline()` | Vừa trigger side-effect, vừa return trạng thái |
| `run_data_processing()` | Return `dict` thô gồm status + files + errors |
| `IngestService._records` | In-memory dict dùng như cả Write Model lẫn Read Model |

### Vấn đề khác

- `SavingHandler` tồn tại nhưng không được gắn vào `build_hscode_pipeline()` — bug tiềm ẩn.
- `ingest_pipeline()` và `IngestService.run()` là hai entrypoint song song, gây nhầm lẫn vai trò.
- Module `data_ingest` chỉ là thin orchestrator, không có domain logic riêng — **sẽ bị loại bỏ**.

---

## 4. Cấu trúc thư mục mới

> **Lưu ý quan trọng:** Module `data_ingest` bị loại bỏ. Mỗi module được chia thành `{module}.controller` (điều phối pipeline) và `{module}.application` (logic nghiệp vụ).

```
src/
│
├── shared_kernel/                        # Shared domain primitives — KHÔNG có infrastructure
│   └── domain/
│       ├── value_objects.py              # FileSource, FileDownloadStatus, ProcessingStatus
│       ├── base_model.py                 # CustomBaseModel không có _to_doc/_to_model
│       └── events.py                     # Domain events (FilesDownloaded, ProcessingCompleted)
│
├── infrastructure_shared/                # Shared infrastructure — KHÔNG có domain logic
│   ├── mongo/
│   │   ├── client.py                     # MongoDBClient (injectable, không phải global singleton)
│   │   └── base_repository.py            # BaseMongoRepository
│   ├── settings/
│   │   ├── base_setting.py               # AppBaseSetting
│   │   ├── mongo_setting.py
│   │   ├── postgres_setting.py
│   │   ├── google_drive_setting.py
│   │   ├── google_ai_studio_setting.py
│   │   └── s3_setting.py
│   └── logging/
│       └── logger.py
│
├── data_loader/
│   ├── data_loader.controller/           # Điều phối pipeline của module loader
│   │   └── loader_controller.py          # LoaderController — wire và gọi command handler
│   └── data_loader.application/
│       ├── domain/
│       │   ├── models/
│       │   │   ├── base_file_model.py    # BaseFileModel (bỏ _to_doc/_to_model)
│       │   │   ├── google_drive_file.py
│       │   │   ├── s3_file.py
│       │   │   ├── api_file.py
│       │   │   └── download_response.py
│       │   ├── ports/
│       │   │   ├── downloader.py         # IDownloader Protocol
│       │   │   └── file_repository.py    # IFileRepository Protocol
│       │   └── services/
│       │       └── file_dispatcher.py    # FileDispatcher — chỉ biết IDownloader, không biết concrete
│       ├── application/
│       │   ├── commands/
│       │   │   └── load_files_command.py         # LoadFilesCommand dataclass
│       │   ├── command_handlers/
│       │   │   └── load_files_handler.py         # LoadFilesCommandHandler
│       │   ├── queries/
│       │   │   └── get_download_result_query.py  # GetDownloadResultQuery dataclass
│       │   ├── query_handlers/
│       │   │   └── get_download_result_handler.py
│       │   └── ports/
│       │       └── download_result_repository.py # IDownloadResultRepository (output port)
│       └── infrastructure/
│           ├── downloaders/
│           │   ├── google_drive_downloader.py
│           │   ├── s3_downloader.py
│           │   └── api_downloader.py
│           ├── repositories/
│           │   ├── google_drive_file_repository.py
│           │   └── mappers/
│           │       └── google_drive_file_mapper.py   # Tách persistence mapping ra đây
│           └── services/
│               ├── google_drive_service.py
│               ├── s3_service.py
│               └── http_api_service.py
│
├── data_processing/
│   ├── data_processing.controller/       # Điều phối pipeline của module processing
│   │   └── processing_controller.py      # ProcessingController
│   └── data_processing.application/
│       ├── domain/
│       │   ├── models/
│       │   │   ├── processed_data.py     # ProcessedData, ProcessingStatus
│       │   │   └── raw_data.py           # RawData
│       │   ├── handlers/
│       │   │   ├── base_handler.py           # BaseProcessingHandler ABC
│       │   │   ├── validation_handler.py
│       │   │   ├── group_by_buyer_handler.py
│       │   │   ├── separate_data_handler.py
│       │   │   └── saving_handler.py
│       │   └── ports/
│       │       └── raw_data_repository.py    # IRawDataRepository Protocol
│       ├── application/
│       │   ├── commands/
│       │   │   └── process_files_command.py  # ProcessFilesCommand dataclass
│       │   ├── command_handlers/
│       │   │   └── process_files_handler.py  # ProcessFilesCommandHandler
│       │   ├── queries/
│       │   │   └── get_processing_result_query.py
│       │   ├── query_handlers/
│       │   │   └── get_processing_result_handler.py
│       │   └── pipeline_factory/
│       │       └── hscode_pipeline_factory.py  # build_hscode_pipeline() — inject ports
│       └── infrastructure/
│           ├── repositories/
│           │   └── raw_data_repository.py     # Implements IRawDataRepository
│           └── services/
│               ├── ai_api_caller/
│               │   └── clean_buyer_service.py
│               └── buyer_mapping_service.py
│
└── composition_root/                     # Nơi DUY NHẤT biết về tất cả concrete classes
    └── container.py                      # Wire toàn bộ dependency graph
```

---

## 5. Quy ước đặt tên và phân chia layer

### Controller là gì trong ngữ cảnh này?

> **Controller ở đây KHÔNG phải REST API controller.** Đây là lớp điều phối pipeline — tương đương `Orchestrator` hoặc `Coordinator` trong một số kiến trúc khác.

Controller chịu trách nhiệm:
- Nhận yêu cầu từ Airflow DAG, script, hoặc caller bên ngoài.
- Dịch yêu cầu thành Command hoặc Query object.
- Gọi Command Handler hoặc Query Handler tương ứng.
- **Không chứa business logic.**
- **Không biết về infrastructure** (không import repo hay service trực tiếp).

```python
# data_loader/data_loader.controller/loader_controller.py

class LoaderController:
    """
    Điều phối pipeline loading. Không chứa business logic.
    Nhận raw params -> tạo Command -> gọi Handler.
    """
    def __init__(self, load_handler: LoadFilesCommandHandler):
        self._load_handler = load_handler

    def run(
        self,
        run_id: str,
        source: str,
        dest_path: str,
        **kwargs,
    ) -> None:
        command = LoadFilesCommand(
            run_id=run_id,
            source=FileSource(source),
            dest_path=dest_path,
            kwargs=kwargs,
        )
        self._load_handler.handle(command)
```

### Phân biệt rõ trách nhiệm

| Thành phần | Nằm ở | Trách nhiệm |
|---|---|---|
| `{module}.controller/` | Controller layer | Dịch input → Command/Query, gọi Handler |
| `domain/models/` | Domain | Entity, Value Object — không có side-effect |
| `domain/ports/` | Domain | Interface/Protocol cho external dependencies |
| `domain/services/` | Domain | Domain logic thuần (ví dụ: FileDispatcher chỉ biết IDownloader) |
| `application/commands/` | Application | Dataclass mô tả ý định write |
| `application/command_handlers/` | Application | Thực thi Command, không trả data |
| `application/queries/` | Application | Dataclass mô tả câu hỏi read |
| `application/query_handlers/` | Application | Trả View Model, không có side-effect |
| `application/pipeline_factory/` | Application | Wire handler chain với injected ports |
| `infrastructure/` | Infrastructure | Implement ports: DB, HTTP, File, AI |

---

## 6. Hướng dẫn refactor từng module

### 6.1 Loại bỏ `data_ingest`

Module `data_ingest` hiện chỉ là thin orchestrator gọi `run_data_loader()` rồi `run_data_processing()`. Toàn bộ trách nhiệm này được chuyển vào:

- `data_loader.controller/loader_controller.py` — điều phối loader.
- `data_processing.controller/processing_controller.py` — điều phối processing.
- `composition_root/container.py` — wire hai controller với nhau và gọi theo thứ tự.

**Xóa:**
```
src/data_ingest/   ← xóa toàn bộ
```

**Không cần migration** vì `IngestService` hiện tại chưa hoàn chỉnh (logic đang comment), và `ingest_pipeline()` chỉ là function thẳng không có state phức tạp.

---

### 6.2 Refactor `data_loader`

#### 6.2.1 Tách `FileDispatcher` khỏi concrete downloaders

**Trước (vi phạm):**
```python
# data_loader/domain/services/file_dispatcher.py
from data_loader.application.downloaders.google_drive_downloader import GoogleDriveDownloader  # ❌

class FileDispatcher:
    def regist_all(self):
        self.register(FileSource.GOOGLE_DRIVE, GoogleDriveDownloader())  # ❌ Domain biết Implementation
```

**Sau (đúng):**
```python
# data_loader/data_loader.application/domain/services/file_dispatcher.py
from data_loader.data_loader.application.domain.ports.downloader import IDownloader  # ✅ Chỉ biết Port

class FileDispatcher:
    def __init__(self):
        self._registry: dict[FileSource, IDownloader] = {}

    def register(self, source: FileSource, downloader: IDownloader) -> None:
        self._registry[source] = downloader

    def get_file_info(self, source: FileSource, **kwargs) -> BaseFileModel:
        return self._registry[source].get_file_info(**kwargs)

    def download(self, file: BaseFileModel, dest_path: str, **kwargs) -> list[DownloadResponse]:
        return self._registry[file.original].download(file, dest_path, **kwargs)

    # KHÔNG có regist_all() — việc đăng ký concrete là của composition_root
```

#### 6.2.2 Tách persistence mapper khỏi domain model

**Trước (vi phạm):**
```python
# data_loader/domain/models/google_drive_file.py
class GoogleDriveFile(BaseFileModel):
    def _to_doc(self) -> dict:          # ❌ Domain biết MongoDB document format
        return {"_id": self.file_id, "name": self.name, ...}

    @classmethod
    def _to_model(cls, doc: dict):      # ❌
        return cls(file_id=doc["_id"], ...)
```

**Sau (đúng):**
```python
# data_loader/data_loader.application/domain/models/google_drive_file.py
class GoogleDriveFile:
    file_id: str
    name: str
    drive_file_id: str
    mime_type: str
    # Không có _to_doc, _to_model — domain model thuần túy

# data_loader/data_loader.application/infrastructure/repositories/mappers/google_drive_file_mapper.py
class GoogleDriveFileMapper:
    @staticmethod
    def to_document(file: GoogleDriveFile) -> dict:
        return {"_id": file.file_id, "name": file.name, "drive_file_id": file.drive_file_id}

    @staticmethod
    def from_document(doc: dict) -> GoogleDriveFile:
        return GoogleDriveFile(file_id=doc["_id"], name=doc["name"], ...)
```

#### 6.2.3 Command Handler cho loader

```python
# data_loader/data_loader.application/application/commands/load_files_command.py
@dataclass
class LoadFilesCommand:
    run_id: str
    source: FileSource
    dest_path: str
    kwargs: dict

# data_loader/data_loader.application/application/command_handlers/load_files_handler.py
class LoadFilesCommandHandler:
    def __init__(
        self,
        dispatcher: FileDispatcher,
        result_repo: IDownloadResultRepository,   # Output port — lưu kết quả
    ):
        self._dispatcher = dispatcher
        self._result_repo = result_repo

    def handle(self, command: LoadFilesCommand) -> None:
        file_info = self._dispatcher.get_file_info(command.source, **command.kwargs)
        responses = self._dispatcher.download(file_info, command.dest_path)
        successful = [r for r in responses if r.file_download_status == FileDownloadStatus.SUCCESS]
        self._result_repo.save_batch(command.run_id, successful)
        # KHÔNG return gì — caller dùng Query để đọc kết quả
```

#### 6.2.4 Controller

```python
# data_loader/data_loader.controller/loader_controller.py
class LoaderController:
    def __init__(self, load_handler: LoadFilesCommandHandler):
        self._load_handler = load_handler

    def run(self, run_id: str, source: str, dest_path: str, **kwargs) -> None:
        cmd = LoadFilesCommand(
            run_id=run_id,
            source=FileSource(source),
            dest_path=dest_path,
            kwargs=kwargs,
        )
        self._load_handler.handle(cmd)
```

---

### 6.3 Refactor `data_processing`

#### 6.3.1 Hoàn thiện pipeline factory — gắn SavingHandler

**Vấn đề hiện tại:** `SavingHandler` tồn tại nhưng không được gắn vào chain sau `SeperateDataHandler`.

```python
# data_processing/data_processing.application/application/pipeline_factory/hscode_pipeline_factory.py

@dataclass
class ExportConfig:
    export_dir: Path
    count_threshold: int
    count_column: str

def build_hscode_pipeline(
    raw_data_repo: IRawDataRepository,   # Inject port, không inject concrete
    export_config: ExportConfig,
) -> BaseProcessingHandler:
    saving = SavingHandler(
        export_dir=export_config.export_dir,
        count_threshold=export_config.count_threshold,
        count_column=export_config.count_column,
    )
    separate = SeperateDataHandler(raw_data_repo=raw_data_repo)
    separate.set_next(saving)

    group = GroupByBuyerByAddressHandler()
    group.set_next(separate)

    validation = ValidationHandler()
    validation.set_next(group)

    return validation
    # Chain hoàn chỉnh: Validation → Group → Separate → Saving ✅
```

#### 6.3.2 Tách IRawDataRepository khỏi SeperateDataHandler

**Trước:**
```python
class SeperateDataHandler(BaseProcessingHandler):
    def __init__(self):
        self._raw_data_service = RawDataServiceMock()  # ❌ Hardcode mock
```

**Sau:**
```python
# data_processing/data_processing.application/domain/ports/raw_data_repository.py
class IRawDataRepository(Protocol):
    def save(self, df: pd.DataFrame) -> None: ...

# data_processing/data_processing.application/domain/handlers/separate_data_handler.py
class SeperateDataHandler(BaseProcessingHandler):
    def __init__(self, raw_data_repo: IRawDataRepository):  # ✅ Inject port
        self._raw_data_repo = raw_data_repo
```

#### 6.3.3 Command Handler cho processing

```python
# data_processing/data_processing.application/application/commands/process_files_command.py
@dataclass
class ProcessFilesCommand:
    run_id: str
    files: list[dict]   # [{"file_id": str, "local_path": str}]
    execution_date: str

# data_processing/data_processing.application/application/command_handlers/process_files_handler.py
class ProcessFilesCommandHandler:
    def __init__(self, pipeline: BaseProcessingHandler, result_repo: IProcessingResultRepository):
        self._pipeline = pipeline
        self._result_repo = result_repo

    def handle(self, command: ProcessFilesCommand) -> None:
        for file in command.files:
            data = ProcessedData(
                file_id=file["file_id"],
                local_path=file["local_path"],
            )
            result = self._pipeline.handle(data)
            self._result_repo.save(command.run_id, result)
        # KHÔNG return gì
```

#### 6.3.4 Query cho kết quả processing

```python
# data_processing/data_processing.application/application/queries/get_processing_result_query.py
@dataclass
class GetProcessingResultQuery:
    run_id: str

@dataclass
class ProcessingResultView:          # Read Model — tách biệt khỏi ProcessedData
    run_id: str
    total: int
    success: int
    failed: int
    files: list[dict]
    errors: list[str]

# data_processing/data_processing.application/application/query_handlers/get_processing_result_handler.py
class GetProcessingResultQueryHandler:
    def __init__(self, result_repo: IProcessingResultRepository):
        self._result_repo = result_repo

    def handle(self, query: GetProcessingResultQuery) -> ProcessingResultView:
        return self._result_repo.get_view(query.run_id)
```

#### 6.3.5 Controller

```python
# data_processing/data_processing.controller/processing_controller.py
class ProcessingController:
    def __init__(
        self,
        process_handler: ProcessFilesCommandHandler,
        result_query_handler: GetProcessingResultQueryHandler,
    ):
        self._process_handler = process_handler
        self._result_query_handler = result_query_handler

    def run(self, run_id: str, files: list[dict], execution_date: str) -> None:
        cmd = ProcessFilesCommand(run_id=run_id, files=files, execution_date=execution_date)
        self._process_handler.handle(cmd)

    def get_result(self, run_id: str) -> ProcessingResultView:
        return self._result_query_handler.handle(GetProcessingResultQuery(run_id=run_id))
```

---

### 6.4 Refactor `shared`

Tách `shared` thành hai package với boundary rõ ràng:

#### `shared_kernel/` — Chỉ domain primitives, zero infrastructure

```python
# shared_kernel/domain/value_objects.py
class FileSource(str, Enum):
    GOOGLE_DRIVE = "google_drive"
    S3 = "s3"
    API = "api"

class FileDownloadStatus(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    SUCCESS = "success"
    FAILED = "failed"

class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"

# shared_kernel/domain/base_model.py
class CustomBaseModel(BaseModel):
    # Chỉ chứa config Pydantic, KHÔNG có _to_doc, _to_model
    model_config = ConfigDict(arbitrary_types_allowed=True)
```

#### `infrastructure_shared/` — Infrastructure concerns được inject, không phải global import

```python
# infrastructure_shared/mongo/client.py
class MongoDBClient:
    """Injectable MongoDB client — không dùng Singleton toàn cục."""
    def __init__(self, setting: MongoSetting):
        self._client = pymongo.MongoClient(**setting.build_client_kwargs())

    @property
    def db(self):
        return self._client[self._setting.mongo_db_name]
```

---

## 7. Composition Root

`composition_root/container.py` là **nơi duy nhất** trong hệ thống biết về tất cả concrete implementations. Không nơi nào khác được phép import concrete class từ infrastructure.

```python
# composition_root/container.py

from infrastructure_shared.mongo.client import MongoDBClient
from infrastructure_shared.settings.mongo_setting import MongoSetting
from infrastructure_shared.settings.s3_setting import S3Setting
from infrastructure_shared.settings.google_drive_setting import GoogleDriveSetting

from data_loader.data_loader.application.domain.services.file_dispatcher import FileDispatcher
from data_loader.data_loader.application.infrastructure.downloaders.google_drive_downloader import GoogleDriveDownloader
from data_loader.data_loader.application.infrastructure.downloaders.s3_downloader import S3Downloader
from data_loader.data_loader.application.infrastructure.downloaders.api_downloader import ApiDownloader
from data_loader.data_loader.application.infrastructure.services.google_drive_service import GoogleDriveService
from data_loader.data_loader.application.infrastructure.services.s3_service import S3Service
from data_loader.data_loader.application.infrastructure.services.http_api_service import HTTPAPIService
from data_loader.data_loader.application.infrastructure.repositories.google_drive_file_repository import GoogleDriveFileRepository
from data_loader.data_loader.application.application.command_handlers.load_files_handler import LoadFilesCommandHandler
from data_loader.data_loader.controller.loader_controller import LoaderController

from data_processing.data_processing.application.infrastructure.repositories.raw_data_repository import RawDataRepository
from data_processing.data_processing.application.application.pipeline_factory.hscode_pipeline_factory import build_hscode_pipeline, ExportConfig
from data_processing.data_processing.application.application.command_handlers.process_files_handler import ProcessFilesCommandHandler
from data_processing.data_processing.application.application.query_handlers.get_processing_result_handler import GetProcessingResultQueryHandler
from data_processing.data_processing.controller.processing_controller import ProcessingController


def build_loader_controller() -> LoaderController:
    mongo = MongoDBClient(MongoSetting())
    gd_setting = GoogleDriveSetting()

    dispatcher = FileDispatcher()
    dispatcher.register(
        FileSource.GOOGLE_DRIVE,
        GoogleDriveDownloader(
            service=GoogleDriveService(gd_setting),
            repo=GoogleDriveFileRepository(mongo),
        )
    )
    dispatcher.register(FileSource.S3, S3Downloader(setting=S3Setting()))
    dispatcher.register(FileSource.API, ApiDownloader(service=HTTPAPIService()))

    from data_loader.data_loader.application.infrastructure.repositories.download_result_repository import DownloadResultRepository
    load_handler = LoadFilesCommandHandler(
        dispatcher=dispatcher,
        result_repo=DownloadResultRepository(mongo),
    )
    return LoaderController(load_handler=load_handler)


def build_processing_controller() -> ProcessingController:
    mongo = MongoDBClient(MongoSetting())
    raw_data_repo = RawDataRepository(output_path=Path("output/clean_data"))
    export_config = ExportConfig(
        export_dir=Path("output/export"),
        count_threshold=10,
        count_column="buyer_count",
    )
    pipeline = build_hscode_pipeline(raw_data_repo=raw_data_repo, export_config=export_config)

    from data_processing.data_processing.application.infrastructure.repositories.processing_result_repository import ProcessingResultRepository
    result_repo = ProcessingResultRepository(mongo)

    process_handler = ProcessFilesCommandHandler(pipeline=pipeline, result_repo=result_repo)
    result_query_handler = GetProcessingResultQueryHandler(result_repo=result_repo)

    return ProcessingController(
        process_handler=process_handler,
        result_query_handler=result_query_handler,
    )


def run_full_pipeline(run_id: str, execution_date: str, source: str, dest_path: str, **kwargs) -> None:
    """
    Entry point cho Airflow DAG hoặc script.
    Thay thế hoàn toàn ingest_pipeline() cũ.
    """
    loader_ctrl = build_loader_controller()
    processing_ctrl = build_processing_controller()

    # Step 1: Load (Command — không trả data)
    loader_ctrl.run(run_id=run_id, source=source, dest_path=dest_path, **kwargs)

    # Step 2: Lấy danh sách file thành công (Query)
    from data_loader.data_loader.application.application.query_handlers.get_download_result_handler import GetDownloadResultQueryHandler
    # ... wire và gọi query handler để lấy successful files

    # Step 3: Process (Command — không trả data)
    processing_ctrl.run(run_id=run_id, files=successful_files, execution_date=execution_date)
```

---

## 8. Thứ tự thực hiện

### Sprint 1 — Fix ngay, rủi ro thấp (1-2 ngày)

```
[ ] Gắn SavingHandler vào build_hscode_pipeline() sau SeperateDataHandler
[ ] Fix exception handling và comment code trong run_data_processing()
[ ] Đổi tên lỗi chính tả: ingest_pipline → ingest_pipeline, SeperateData → SeparateData
[ ] Tạo shared_kernel/ với value_objects.py, base_model.py
```

### Sprint 2 — Tách structure, không đổi behavior (3-5 ngày)

```
[ ] Tạo thư mục {module}.controller/ và {module}.application/ cho data_loader và data_processing
[ ] Di chuyển code vào đúng vị trí (chưa refactor logic, chỉ di chuyển)
[ ] Tách _to_doc/_to_model thành Mapper class trong infrastructure/repositories/mappers/
[ ] Tách regist_all() ra khỏi FileDispatcher, đưa việc đăng ký vào container.py
```

### Sprint 3 — CQRS implementation (3-5 ngày)

```
[ ] Tạo Command/Query dataclasses cho data_loader
[ ] Tạo LoadFilesCommandHandler, GetDownloadResultQueryHandler
[ ] Tạo Command/Query dataclasses cho data_processing
[ ] Tạo ProcessFilesCommandHandler, GetProcessingResultQueryHandler
[ ] Tạo IDownloadResultRepository, IProcessingResultRepository ports và implementations
[ ] Tạo LoaderController, ProcessingController
```

### Sprint 4 — Composition Root và cleanup (2-3 ngày)

```
[ ] Tạo composition_root/container.py với đầy đủ wiring
[ ] Tạo run_full_pipeline() thay thế ingest_pipeline()
[ ] Xóa data_ingest/ module
[ ] Tách infrastructure_shared/ khỏi shared/
[ ] Đảm bảo không còn global singleton import trong domain/application layer
```

### Sprint 5 — Testing (song song với Sprint 3-4)

```
[ ] Viết unit test cho mỗi Command Handler với fake/mock port
[ ] Viết unit test cho mỗi Query Handler với fake read repo
[ ] Viết integration test cho full pipeline với fake external services
[ ] Viết unit test cho FileDispatcher với mock IDownloader
```

---

## 9. Checklist xác nhận

Sau khi refactor xong, agent/developer cần verify toàn bộ checklist dưới đây:

### Clean Architecture

- [ ] Không có file nào trong `domain/` import từ `infrastructure/`
- [ ] Không có file nào trong `domain/` import từ `application/`
- [ ] Không có `_to_doc()` hay `_to_model()` trong domain model nào
- [ ] Tất cả external dependency (DB, HTTP, File) đều đứng sau một Port (Protocol/Interface)
- [ ] `shared_kernel/domain/` không import bất kỳ library infrastructure nào (pymongo, boto3, requests, google-api)

### CQRS

- [ ] Không có Command Handler nào trả về data (chỉ return `None`)
- [ ] Không có Query Handler nào thực hiện write operation
- [ ] Tất cả View Model (Read Model) tách biệt khỏi Domain Model
- [ ] Airflow DAG / caller script chỉ gọi Controller — không gọi trực tiếp Handler hay Service

### FileDispatcher

- [ ] `FileDispatcher` không import bất kỳ concrete Downloader nào
- [ ] Không còn `regist_all()` trong `FileDispatcher`
- [ ] Việc đăng ký Downloader chỉ xảy ra trong `composition_root/container.py`

### Pipeline Factory

- [ ] `build_hscode_pipeline()` trả về chain: `Validation → Group → Separate → Saving`
- [ ] `SeperateDataHandler` nhận `IRawDataRepository` qua constructor injection
- [ ] `build_hscode_pipeline()` nhận Port interfaces, không nhận concrete implementations

### Module structure

- [ ] Không còn `data_ingest/` module
- [ ] Mỗi module có đủ `{module}.controller/` và `{module}.application/`
- [ ] `{module}.controller/` không chứa business logic
- [ ] `composition_root/container.py` là nơi duy nhất import từ cả `infrastructure` và `domain/application`

### Dependency graph

```
shared_kernel          ← không phụ thuộc ai
infrastructure_shared  ← phụ thuộc shared_kernel
data_loader.application/domain       ← phụ thuộc shared_kernel
data_loader.application/application  ← phụ thuộc domain
data_loader.application/infrastructure ← phụ thuộc domain + infrastructure_shared
data_loader.controller ← phụ thuộc application/command_handlers, application/queries
data_processing.*      ← tương tự data_loader
composition_root       ← phụ thuộc tất cả (đây là điểm duy nhất được phép)
```

---

*Tài liệu này được tạo để hỗ trợ refactor hệ thống STSDataIngestion. Mọi thay đổi về kiến trúc cần được review bởi Senior Engineer trước khi merge vào production branch.*
