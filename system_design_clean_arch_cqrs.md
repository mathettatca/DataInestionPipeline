# System Design Guide: Clean Architecture + CQRS + Repository Pattern
> Tài liệu thiết kế dành cho agent/developer **xây dựng mới** hệ thống `STSDataIngestion` từ đầu (greenfield).
> Đọc kỹ phần lý thuyết, sau đó làm theo từng bước trong phần thực thi để có một codebase đúng kiến trúc ngay từ commit đầu tiên.

---

## Mục lục

1. [Clean Architecture là gì?](#1-clean-architecture-là-gì)
2. [CQRS là gì?](#2-cqrs-là-gì)
3. [Repository Pattern & BaseRepository](#3-repository-pattern--baserepository)
4. [Generic Response `Response[T]`](#4-generic-response-responset)
5. [Cấu trúc thư mục hệ thống](#5-cấu-trúc-thư-mục-hệ-thống)
6. [Quy ước đặt tên và phân chia layer](#6-quy-ước-đặt-tên-và-phân-chia-layer)
7. [Hướng dẫn xây dựng từng module](#7-hướng-dẫn-xây-dựng-từng-module)
8. [Composition Root](#8-composition-root)
9. [Thứ tự thực hiện & Checklist](#9-thứ-tự-thực-hiện--checklist)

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
- `Domain` → `Infrastructure` ❌ **Cấm tuyệt đối**
- `Domain` → `Application` ❌ **Cấm tuyệt đối**

### Port & Adapter (Hexagonal)

Clean Architecture được kết hợp với Hexagonal Architecture thông qua khái niệm **Port** và **Adapter**:

- **Port** = Interface được định nghĩa ở **Domain** hoặc **Application**, mô tả *khả năng* cần thiết (ví dụ: `IFileRepository`, `IDownloader`).
- **Adapter** = Implementation cụ thể ở **Infrastructure** (ví dụ: `MongoFileRepository`, `GoogleDriveDownloader`).

Domain/Application không bao giờ import Adapter. Chúng chỉ nói chuyện qua Port.

### Ví dụ áp dụng vào hệ thống này

```python
# Domain định nghĩa Port
# data_loader/domain/ports/downloader.py
class IDownloader(Protocol):
    def download(self, file: BaseFileModel, dest_path: str) -> list[DownloadResponse]: ...

# Infrastructure implement Port
# data_loader/infrastructure/downloaders/google_drive_downloader.py
class GoogleDriveDownloader:
    def download(self, file: GoogleDriveFile, dest_path: str) -> list[DownloadResponse]:
        ...  # Dùng GoogleDriveService cụ thể
```

Khi thiết kế Domain, **không bao giờ** import concrete class từ Infrastructure — kể cả khi điều đó tiện cho việc viết code nhanh.

---

## 2. CQRS là gì?

### Định nghĩa

**CQRS (Command Query Responsibility Segregation)** là pattern tách biệt hoàn toàn hai loại thao tác:

| Loại | Tên | Mục đích | Trả về |
|---|---|---|---|
| **Write** | Command | Thay đổi trạng thái hệ thống (side-effect) | `Response[None]` |
| **Read** | Query | Đọc trạng thái, không thay đổi gì | `Response[ViewModel]` |

### Nguyên tắc cốt lõi

> **Một hàm hoặc là thay đổi trạng thái, hoặc là trả về dữ liệu — không bao giờ cả hai.**

### Cấu trúc Command

```python
# 1. Command object — mô tả ý định
@dataclass(frozen=True)
class LoadFilesCommand:
    run_id: str
    source: FileSource
    dest_path: str
    kwargs: dict

# 2. Command Handler — thực thi, không trả data nghiệp vụ
class LoadFilesCommandHandler:
    def handle(self, command: LoadFilesCommand) -> Response[None]:
        # Download files, lưu kết quả vào repo
        # Chỉ trả Response báo trạng thái thực thi, KHÔNG trả data
        ...
```

### Cấu trúc Query

```python
# 1. Query object — mô tả câu hỏi
@dataclass(frozen=True)
class GetIngestionStatusQuery:
    run_id: str

# 2. View Model — Read Model tách biệt khỏi Domain Model
@dataclass(frozen=True)
class IngestionStatusView:
    run_id: str
    status: str
    files_total: int
    files_done: int
    files_failed: int

# 3. Query Handler — đọc, không có side-effect
class GetIngestionStatusQueryHandler:
    def handle(self, query: GetIngestionStatusQuery) -> Response[IngestionStatusView]:
        view = self._read_repo.get_status(query.run_id)
        return Response.ok(view)
```

### Vì sao tách trong hệ thống này

- **Airflow DAG** gọi `LoadFilesCommandHandler.handle(cmd)` — chỉ nhận `Response[None]` để biết thành/bại.
- **Monitoring/Logging/UI** gọi `GetProcessingResultQueryHandler.handle(query)` — chỉ đọc View Model.
- Hai luồng hoàn toàn tách biệt, có thể scale, test, và thay thế độc lập (ví dụ: dựng Read Model riêng trên Elasticsearch nếu sau này cần).

---

## 3. Repository Pattern & BaseRepository

### Vì sao có Repository Pattern

Repository Pattern là **một dạng cụ thể của Port & Adapter**, chuyên cho persistence:

- **Tách** business logic khỏi chi tiết lưu trữ (MongoDB, PostgreSQL, S3, …).
- **Đứng sau Port**: Application layer khai báo `IFileRepository` (Protocol/ABC); Infrastructure cung cấp implementation cụ thể.
- **Dễ thay backend**: chuyển từ MongoDB sang PostgreSQL chỉ cần viết một concrete repository mới, không đụng vào Domain/Application.
- **Dễ test**: trong unit test có thể inject `InMemoryFileRepository` thay cho concrete repo.

### Hierarchy

Để tránh trùng lặp CRUD code giữa các repository, ta tổ chức theo cây kế thừa:

```
BaseRepository[T]                       (abstract — định nghĩa CRUD signature)
  ├── BaseMongoRepository[T]            (implement bằng motor/AsyncIOMotorClient)
  └── BaseSqlRepository[T]              (implement bằng SQLAlchemy AsyncSession)
```

- `BaseRepository[T]` là **abstract**, chỉ khai báo signature CRUD.
- `BaseMongoRepository[T]` và `BaseSqlRepository[T]` cung cấp implementation **một lần duy nhất** cho CRUD.
- Mỗi concrete repository ngoài đời thực chỉ cần kế thừa base tương ứng, khai báo entity type, collection/table name, và mapper. **Không bao giờ viết lại signature CRUD.**

### CRUD signature

Mọi method trả về `Response[T]` (xem [phần 4](#4-generic-response-responset)) để chuẩn hoá error handling.

| Method | Signature | Trả về |
|---|---|---|
| `create` | `create(entity: T) -> Response[T]` | Entity vừa tạo |
| `get_by_id` | `get_by_id(id: str) -> Response[T \| None]` | Entity hoặc `None` |
| `list` | `list(filter: dict, limit: int, skip: int) -> Response[list[T]]` | Danh sách entity |
| `update` | `update(id: str, patch: dict) -> Response[T]` | Entity sau khi update |
| `delete` | `delete(id: str) -> Response[bool]` | `True` nếu đã xoá |

### Mapper — tách persistence khỏi domain

Domain Model là Python class thuần, **không biết** về document/row format. Việc convert giữa entity và bản ghi lưu trữ thuộc về **Mapper**:

```python
# domain/models/google_drive_file.py
@dataclass
class GoogleDriveFile:
    file_id: str
    name: str
    drive_file_id: str
    mime_type: str

# infrastructure/repositories/mappers/google_drive_file_mapper.py
class GoogleDriveFileMapper:
    @staticmethod
    def to_document(file: GoogleDriveFile) -> dict:
        return {
            "_id": file.file_id,
            "name": file.name,
            "drive_file_id": file.drive_file_id,
            "mime_type": file.mime_type,
        }

    @staticmethod
    def from_document(doc: dict) -> GoogleDriveFile:
        return GoogleDriveFile(
            file_id=doc["_id"],
            name=doc["name"],
            drive_file_id=doc["drive_file_id"],
            mime_type=doc["mime_type"],
        )
```

### Vị trí trong codebase

- `BaseRepository[T]`, `BaseMongoRepository[T]`, `BaseSqlRepository[T]` → `building_block/infrastructure/persistence/`.
- Concrete repository (ví dụ `GoogleDriveFileRepository`) → `{module}/infrastructure/repositories/`.
- Mapper → `{module}/infrastructure/repositories/mappers/`.

Concrete repository chỉ là **một class rất mỏng**:

```python
class GoogleDriveFileRepository(BaseMongoRepository[GoogleDriveFile]):
    collection_name = "google_drive_files"
    mapper = GoogleDriveFileMapper
```

Toàn bộ CRUD đã có sẵn từ `BaseMongoRepository`.

---

## 4. Generic Response `Response[T]`

### Vì sao cần

- **Chuẩn hoá** kết quả trả về xuyên các tầng: Repository → Use Case (Handler) → Controller.
- **Không để exception lan tự do** sang Application/Domain. Exception ở Infrastructure (ví dụ `pymongo.errors.OperationFailure`) phải được Repository bắt và bọc trong `Response.error(...)`.
- **Dễ map sang HTTP/Airflow status** ở ranh giới hệ thống.

### Định nghĩa

`Response[T]` là domain primitive — đặt tại `building_block/domain/response.py` để mọi layer đều có thể dùng mà không vi phạm Dependency Rule (vì `building_block/domain/` là vòng trong cùng).

```python
# building_block/domain/response.py
from dataclasses import dataclass
from enum import Enum
from typing import Generic, TypeVar

T = TypeVar("T")


class ResponseStatus(str, Enum):
    OK = "ok"
    ERROR = "error"


@dataclass(frozen=True)
class Response(Generic[T]):
    status: ResponseStatus
    data: T | None = None
    message: str | None = None

    @classmethod
    def ok(cls, data: T | None = None, message: str | None = None) -> "Response[T]":
        return cls(status=ResponseStatus.OK, data=data, message=message)

    @classmethod
    def error(cls, message: str, data: T | None = None) -> "Response[T]":
        return cls(status=ResponseStatus.ERROR, data=data, message=message)

    @property
    def is_ok(self) -> bool:
        return self.status == ResponseStatus.OK

    @property
    def is_error(self) -> bool:
        return self.status == ResponseStatus.ERROR
```

### Quy tắc dùng

| Tầng | Kiểu trả | Khi nào dùng |
|---|---|---|
| **Repository** | `Response[T]`, `Response[list[T]]`, `Response[bool]` | Mọi CRUD method |
| **Command Handler** | `Response[None]` | Báo Command thành/bại; KHÔNG kèm domain data |
| **Query Handler** | `Response[ViewModel]` | Trả View Model đã build sẵn |
| **Controller** | `Response[None]` hoặc `Response[ViewModel]` | Forward kết quả từ Handler |
| **Domain Service nội bộ** | Raw type (không `Response`) | Lỗi invariant violation vẫn ném exception |

### Ví dụ

```python
# Repository
async def get_by_id(self, id: str) -> Response[GoogleDriveFile | None]:
    try:
        doc = await self._collection.find_one({"_id": id})
        if doc is None:
            return Response.ok(data=None, message="Not found")
        return Response.ok(data=self.mapper.from_document(doc))
    except Exception as exc:
        return Response.error(message=f"DB error: {exc}")

# Command Handler
def handle(self, command: LoadFilesCommand) -> Response[None]:
    file_info = self._dispatcher.get_file_info(command.source, **command.kwargs)
    responses = self._dispatcher.download(file_info, command.dest_path)
    save_resp = self._result_repo.save_batch(command.run_id, responses)
    if save_resp.is_error:
        return Response.error(message=f"Save failed: {save_resp.message}")
    return Response.ok(message=f"Loaded {len(responses)} files")
```

### Khi nào KHÔNG dùng `Response[T]`

- **Domain Service nội bộ** (ví dụ `FileDispatcher.download()`): vẫn ném exception cho lỗi lập trình. `Response` chỉ xuất hiện ở **ranh giới layer** (Repository ↔ Application ↔ Controller).
- **Constructor**: invariant violation (ví dụ `file_id` rỗng) → raise `ValueError`, không bọc.

---

## 5. Cấu trúc thư mục hệ thống

> Mỗi module nghiệp vụ (`data_loader`, `data_processing`) có 4 sub-folder: `controller/`, `domain/`, `application/`, `infrastructure/`. Hạ tầng dùng chung nằm trong `building_block/`.

```
src/
│
├── building_block/                          # Shared kernel + shared infrastructure
│   ├── domain/
│   │   ├── value_objects.py                 # FileSource, FileDownloadStatus, ProcessingStatus
│   │   ├── base_model.py                    # CustomBaseModel (Pydantic config)
│   │   ├── response.py                      # Response[T], ResponseStatus
│   │   └── events.py                        # Domain events (FilesDownloaded, ProcessingCompleted)
│   ├── infrastructure/
│   │   ├── persistence/
│   │   │   ├── base_repository.py           # BaseRepository[T] (abstract)
│   │   │   ├── mongo/
│   │   │   │   ├── client.py                # MongoDBClient (injectable)
│   │   │   │   └── base_mongo_repository.py # BaseMongoRepository[T]
│   │   │   └── sql/
│   │   │       ├── engine.py                # SQL engine factory
│   │   │       └── base_sql_repository.py   # BaseSqlRepository[T] (SQLAlchemy)
│   │   └── http/
│   │       └── http_client.py               # Optional: shared HTTP client wrapper
│   ├── settings/
│   │   ├── base_setting.py                  # AppBaseSetting (Pydantic Settings)
│   │   ├── mongo_setting.py
│   │   ├── postgres_setting.py
│   │   ├── google_drive_setting.py
│   │   ├── google_ai_studio_setting.py
│   │   └── s3_setting.py
│   └── loggings/
│       └── logger.py                        # get_logger(name) factory
│
├── data_loader/
│   ├── controller/
│   │   └── loader_controller.py             # LoaderController
│   ├── domain/
│   │   ├── models/
│   │   │   ├── base_file_model.py           # BaseFileModel (domain entity, không có mapping logic)
│   │   │   ├── google_drive_file.py
│   │   │   ├── s3_file.py
│   │   │   ├── api_file.py
│   │   │   └── download_response.py
│   │   ├── ports/
│   │   │   ├── downloader.py                # IDownloader Protocol
│   │   │   └── file_repository.py           # IFileRepository Protocol
│   │   └── services/
│   │       └── file_dispatcher.py           # FileDispatcher — chỉ biết IDownloader
│   ├── application/
│   │   ├── commands/
│   │   │   └── load_files_command.py        # LoadFilesCommand dataclass
│   │   ├── command_handlers/
│   │   │   └── load_files_handler.py        # LoadFilesCommandHandler
│   │   ├── queries/
│   │   │   └── get_download_result_query.py # GetDownloadResultQuery dataclass
│   │   ├── query_handlers/
│   │   │   └── get_download_result_handler.py
│   │   └── ports/
│   │       └── download_result_repository.py # IDownloadResultRepository (output port)
│   └── infrastructure/
│       ├── downloaders/
│       │   ├── google_drive_downloader.py   # implement IDownloader
│       │   ├── s3_downloader.py
│       │   └── api_downloader.py
│       ├── repositories/
│       │   ├── google_drive_file_repository.py  # kế thừa BaseMongoRepository
│       │   ├── download_result_repository.py    # kế thừa BaseMongoRepository
│       │   └── mappers/
│       │       ├── google_drive_file_mapper.py
│       │       └── download_result_mapper.py
│       └── services/
│           ├── google_drive_service.py
│           ├── s3_service.py
│           └── http_api_service.py
│
├── data_processing/
│   ├── controller/
│   │   └── processing_controller.py         # ProcessingController
│   ├── domain/
│   │   ├── models/
│   │   │   ├── processed_data.py            # ProcessedData
│   │   │   └── raw_data.py                  # RawData
│   │   ├── handlers/
│   │   │   ├── base_handler.py              # BaseProcessingHandler ABC
│   │   │   ├── validation_handler.py
│   │   │   ├── group_by_buyer_handler.py
│   │   │   ├── separate_data_handler.py
│   │   │   └── saving_handler.py
│   │   └── ports/
│   │       └── raw_data_repository.py       # IRawDataRepository Protocol
│   ├── application/
│   │   ├── commands/
│   │   │   └── process_files_command.py     # ProcessFilesCommand dataclass
│   │   ├── command_handlers/
│   │   │   └── process_files_handler.py     # ProcessFilesCommandHandler
│   │   ├── queries/
│   │   │   └── get_processing_result_query.py
│   │   ├── query_handlers/
│   │   │   └── get_processing_result_handler.py
│   │   └── pipeline_factory/
│   │       └── hscode_pipeline_factory.py   # build_hscode_pipeline() — inject ports
│   └── infrastructure/
│       ├── repositories/
│       │   ├── raw_data_repository.py        # kế thừa BaseMongoRepository hoặc BaseSqlRepository
│       │   └── processing_result_repository.py
│       └── services/
│           ├── ai_api_caller/
│           │   └── clean_buyer_service.py
│           └── buyer_mapping_service.py
│
└── composition_root/                        # Nơi DUY NHẤT biết về tất cả concrete classes
    └── container.py                         # Wire toàn bộ dependency graph
```

### Quy ước về `building_block/`

- **`building_block/domain/`** — chỉ chứa primitives **zero infrastructure**. Không được import `pymongo`, `sqlalchemy`, `boto3`, `requests`, `motor`.
- **`building_block/infrastructure/persistence/`** — chứa base persistence classes; `mongo/` và `sql/` tách rõ.
- **`building_block/settings/`** — Pydantic Settings cho mọi external service. Settings được **inject** vào client, không phải global singleton.
- **`building_block/loggings/`** — logger factory; module nghiệp vụ chỉ gọi `get_logger(__name__)`.

---

## 6. Quy ước đặt tên và phân chia layer

**Controller ở đây KHÔNG phải REST API controller.** Đây là lớp điều phối pipeline — tương đương `Orchestrator` hoặc `Coordinator`. Controller nhận yêu cầu từ Airflow DAG/script, dịch thành Command/Query, gọi Handler tương ứng, và forward `Response[T]`. **Không chứa business logic, không biết về infrastructure.**

### Bảng phân chia trách nhiệm

| Thành phần | Nằm ở | Trách nhiệm |
|---|---|---|
| `{module}/controller/` | Controller | Dịch input → Command/Query, gọi Handler, forward `Response` |
| `domain/models/` | Domain | Entity, Value Object — không có side-effect, không có mapping logic |
| `domain/ports/` | Domain | Interface/Protocol cho external dependencies |
| `domain/services/` | Domain | Domain logic thuần (ví dụ: `FileDispatcher` chỉ biết Port) |
| `application/commands/` | Application | Dataclass mô tả ý định write |
| `application/command_handlers/` | Application | Thực thi Command, trả `Response[None]` |
| `application/queries/` | Application | Dataclass mô tả câu hỏi read |
| `application/query_handlers/` | Application | Trả `Response[ViewModel]`, không có side-effect |
| `application/pipeline_factory/` | Application | Wire handler chain với injected ports |
| `application/ports/` | Application | Output ports cho persistence của use case (Read Repo, Result Repo) |
| `infrastructure/` | Infrastructure | Implement ports: DB, HTTP, File, AI |

---

## 7. Hướng dẫn xây dựng từng module

### 7.1 Xây `building_block`

`building_block` là nền móng — phải làm trước tiên vì mọi module khác phụ thuộc vào đây.

#### 7.1.1 `Response[T]` (đã trình bày ở phần 4)

#### 7.1.2 Value Objects

```python
# building_block/domain/value_objects.py
from enum import Enum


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
```

#### 7.1.3 `BaseRepository[T]` — abstract

```python
# building_block/infrastructure/persistence/base_repository.py
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from building_block.domain.response import Response

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    """Abstract base — định nghĩa CRUD signature dùng chung cho mọi backend."""

    @abstractmethod
    async def create(self, entity: T) -> Response[T]: ...

    @abstractmethod
    async def get_by_id(self, id: str) -> Response[T | None]: ...

    @abstractmethod
    async def list(
        self,
        filter: dict | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> Response[list[T]]: ...

    @abstractmethod
    async def update(self, id: str, patch: dict) -> Response[T]: ...

    @abstractmethod
    async def delete(self, id: str) -> Response[bool]: ...
```

#### 7.1.4 `BaseMongoRepository[T]`

```python
# building_block/infrastructure/persistence/mongo/base_mongo_repository.py
from typing import ClassVar, Generic, TypeVar

from building_block.domain.response import Response
from building_block.infrastructure.persistence.base_repository import BaseRepository
from building_block.infrastructure.persistence.mongo.client import MongoDBClient

T = TypeVar("T")


class BaseMongoRepository(BaseRepository[T], Generic[T]):
    """Concrete repository cho MongoDB. Subclass chỉ cần khai báo `collection_name` và `mapper`."""

    collection_name: ClassVar[str] = ""
    mapper: ClassVar[type] = None  # subclass khai báo Mapper class với to_document/from_document

    def __init__(self, client: MongoDBClient):
        if not self.collection_name:
            raise ValueError(f"{type(self).__name__} thiếu `collection_name`")
        if self.mapper is None:
            raise ValueError(f"{type(self).__name__} thiếu `mapper`")
        self._collection = client.db[self.collection_name]

    async def create(self, entity: T) -> Response[T]:
        try:
            doc = self.mapper.to_document(entity)
            await self._collection.insert_one(doc)
            return Response.ok(data=entity)
        except Exception as exc:
            return Response.error(message=f"Mongo create failed: {exc}")

    async def get_by_id(self, id: str) -> Response[T | None]:
        try:
            doc = await self._collection.find_one({"_id": id})
            if doc is None:
                return Response.ok(data=None, message="Not found")
            return Response.ok(data=self.mapper.from_document(doc))
        except Exception as exc:
            return Response.error(message=f"Mongo get_by_id failed: {exc}")

    async def list(
        self,
        filter: dict | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> Response[list[T]]:
        try:
            cursor = self._collection.find(filter or {}).skip(skip).limit(limit)
            docs = await cursor.to_list(length=limit)
            return Response.ok(data=[self.mapper.from_document(d) for d in docs])
        except Exception as exc:
            return Response.error(message=f"Mongo list failed: {exc}")

    async def update(self, id: str, patch: dict) -> Response[T]:
        try:
            result = await self._collection.find_one_and_update(
                {"_id": id}, {"$set": patch}, return_document=True
            )
            if result is None:
                return Response.error(message=f"Not found: {id}")
            return Response.ok(data=self.mapper.from_document(result))
        except Exception as exc:
            return Response.error(message=f"Mongo update failed: {exc}")

    async def delete(self, id: str) -> Response[bool]:
        try:
            result = await self._collection.delete_one({"_id": id})
            return Response.ok(data=result.deleted_count > 0)
        except Exception as exc:
            return Response.error(message=f"Mongo delete failed: {exc}")
```

```python
# building_block/infrastructure/persistence/mongo/client.py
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
```

#### 7.1.5 `BaseSqlRepository[T]`

```python
# building_block/infrastructure/persistence/sql/base_sql_repository.py
from typing import ClassVar, Generic, TypeVar

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from building_block.domain.response import Response
from building_block.infrastructure.persistence.base_repository import BaseRepository

T = TypeVar("T")


class BaseSqlRepository(BaseRepository[T], Generic[T]):
    """Concrete repository cho SQL (SQLAlchemy AsyncSession).
    Subclass khai báo `model` (SQLAlchemy model class) và `mapper`.
    """

    model: ClassVar[type] = None
    mapper: ClassVar[type] = None

    def __init__(self, session: AsyncSession):
        if self.model is None:
            raise ValueError(f"{type(self).__name__} thiếu `model`")
        if self.mapper is None:
            raise ValueError(f"{type(self).__name__} thiếu `mapper`")
        self._session = session

    async def create(self, entity: T) -> Response[T]:
        try:
            row = self.mapper.to_row(entity)
            self._session.add(row)
            await self._session.flush()
            return Response.ok(data=self.mapper.from_row(row))
        except Exception as exc:
            return Response.error(message=f"SQL create failed: {exc}")

    async def get_by_id(self, id: str) -> Response[T | None]:
        try:
            row = await self._session.get(self.model, id)
            if row is None:
                return Response.ok(data=None, message="Not found")
            return Response.ok(data=self.mapper.from_row(row))
        except Exception as exc:
            return Response.error(message=f"SQL get_by_id failed: {exc}")

    async def list(
        self,
        filter: dict | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> Response[list[T]]:
        try:
            stmt = select(self.model).filter_by(**(filter or {})).offset(skip).limit(limit)
            rows = (await self._session.execute(stmt)).scalars().all()
            return Response.ok(data=[self.mapper.from_row(r) for r in rows])
        except Exception as exc:
            return Response.error(message=f"SQL list failed: {exc}")

    async def update(self, id: str, patch: dict) -> Response[T]:
        try:
            stmt = (
                update(self.model)
                .where(self.model.id == id)
                .values(**patch)
                .returning(self.model)
            )
            row = (await self._session.execute(stmt)).scalar_one_or_none()
            if row is None:
                return Response.error(message=f"Not found: {id}")
            return Response.ok(data=self.mapper.from_row(row))
        except Exception as exc:
            return Response.error(message=f"SQL update failed: {exc}")

    async def delete(self, id: str) -> Response[bool]:
        try:
            stmt = delete(self.model).where(self.model.id == id)
            result = await self._session.execute(stmt)
            return Response.ok(data=result.rowcount > 0)
        except Exception as exc:
            return Response.error(message=f"SQL delete failed: {exc}")
```

#### 7.1.6 Settings

```python
# building_block/settings/base_setting.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppBaseSetting(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# building_block/settings/mongo_setting.py
class MongoSetting(AppBaseSetting):
    uri: str
    db_name: str

    model_config = SettingsConfigDict(env_prefix="MONGO_", env_file=".env")
```

#### 7.1.7 Logger

```python
# building_block/loggings/logger.py
import logging


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
```

---

### 7.2 Xây `data_loader`

#### 7.2.1 Domain models (thuần)

```python
# data_loader/domain/models/google_drive_file.py
from dataclasses import dataclass

from building_block.domain.value_objects import FileSource


@dataclass
class GoogleDriveFile:
    file_id: str
    name: str
    drive_file_id: str
    mime_type: str
    original: FileSource = FileSource.GOOGLE_DRIVE
```

Domain model **không có** `to_document()` / `from_document()` — việc mapping được tách sang Mapper trong infrastructure layer.

#### 7.2.2 Ports

```python
# data_loader/domain/ports/downloader.py
from typing import Protocol

from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse


class IDownloader(Protocol):
    def get_file_info(self, **kwargs) -> BaseFileModel: ...
    def download(self, file: BaseFileModel, dest_path: str, **kwargs) -> list[DownloadResponse]: ...
```

```python
# data_loader/application/ports/download_result_repository.py
from typing import Protocol

from building_block.domain.response import Response
from data_loader.domain.models.download_response import DownloadResponse


class IDownloadResultRepository(Protocol):
    async def save_batch(self, run_id: str, responses: list[DownloadResponse]) -> Response[None]: ...
    async def get_successful(self, run_id: str) -> Response[list[DownloadResponse]]: ...
```

#### 7.2.3 `FileDispatcher` — Domain Service

```python
# data_loader/domain/services/file_dispatcher.py
from building_block.domain.value_objects import FileSource
from data_loader.domain.models.base_file_model import BaseFileModel
from data_loader.domain.models.download_response import DownloadResponse
from data_loader.domain.ports.downloader import IDownloader


class FileDispatcher:
    """Routing engine — chỉ biết Port, không biết concrete Downloader."""

    def __init__(self):
        self._registry: dict[FileSource, IDownloader] = {}

    def register(self, source: FileSource, downloader: IDownloader) -> None:
        self._registry[source] = downloader

    def get_file_info(self, source: FileSource, **kwargs) -> BaseFileModel:
        return self._registry[source].get_file_info(**kwargs)

    def download(self, file: BaseFileModel, dest_path: str, **kwargs) -> list[DownloadResponse]:
        return self._registry[file.original].download(file, dest_path, **kwargs)
```

Việc đăng ký các concrete Downloader **không** xảy ra ở đây — nó là việc của `composition_root/`.

#### 7.2.4 Command & Handler

```python
# data_loader/application/commands/load_files_command.py
from dataclasses import dataclass

from building_block.domain.value_objects import FileSource


@dataclass(frozen=True)
class LoadFilesCommand:
    run_id: str
    source: FileSource
    dest_path: str
    kwargs: dict


# data_loader/application/command_handlers/load_files_handler.py
from building_block.domain.response import Response
from building_block.domain.value_objects import FileDownloadStatus
from data_loader.application.commands.load_files_command import LoadFilesCommand
from data_loader.application.ports.download_result_repository import IDownloadResultRepository
from data_loader.domain.services.file_dispatcher import FileDispatcher


class LoadFilesCommandHandler:
    def __init__(
        self,
        dispatcher: FileDispatcher,
        result_repo: IDownloadResultRepository,
    ):
        self._dispatcher = dispatcher
        self._result_repo = result_repo

    async def handle(self, command: LoadFilesCommand) -> Response[None]:
        try:
            file_info = self._dispatcher.get_file_info(command.source, **command.kwargs)
            responses = self._dispatcher.download(file_info, command.dest_path)
        except Exception as exc:
            return Response.error(message=f"Download failed: {exc}")

        successful = [r for r in responses if r.file_download_status == FileDownloadStatus.SUCCESS]
        save_resp = await self._result_repo.save_batch(command.run_id, successful)
        if save_resp.is_error:
            return Response.error(message=f"Save failed: {save_resp.message}")

        return Response.ok(message=f"Loaded {len(successful)}/{len(responses)} files")
```

#### 7.2.5 Query & Handler

```python
# data_loader/application/queries/get_download_result_query.py
from dataclasses import dataclass


@dataclass(frozen=True)
class GetDownloadResultQuery:
    run_id: str


@dataclass(frozen=True)
class DownloadResultView:
    run_id: str
    files: list[dict]   # [{"file_id": ..., "local_path": ...}]


# data_loader/application/query_handlers/get_download_result_handler.py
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
            return Response.error(message=resp.message)
        view = DownloadResultView(
            run_id=query.run_id,
            files=[{"file_id": r.file_id, "local_path": r.local_path} for r in (resp.data or [])],
        )
        return Response.ok(data=view)
```

#### 7.2.6 Concrete repository (kế thừa BaseMongoRepository)

```python
# data_loader/infrastructure/repositories/mappers/google_drive_file_mapper.py
from data_loader.domain.models.google_drive_file import GoogleDriveFile


class GoogleDriveFileMapper:
    @staticmethod
    def to_document(file: GoogleDriveFile) -> dict:
        return {
            "_id": file.file_id,
            "name": file.name,
            "drive_file_id": file.drive_file_id,
            "mime_type": file.mime_type,
        }

    @staticmethod
    def from_document(doc: dict) -> GoogleDriveFile:
        return GoogleDriveFile(
            file_id=doc["_id"],
            name=doc["name"],
            drive_file_id=doc["drive_file_id"],
            mime_type=doc["mime_type"],
        )


# data_loader/infrastructure/repositories/google_drive_file_repository.py
from building_block.infrastructure.persistence.mongo.base_mongo_repository import BaseMongoRepository
from data_loader.domain.models.google_drive_file import GoogleDriveFile
from data_loader.infrastructure.repositories.mappers.google_drive_file_mapper import GoogleDriveFileMapper


class GoogleDriveFileRepository(BaseMongoRepository[GoogleDriveFile]):
    collection_name = "google_drive_files"
    mapper = GoogleDriveFileMapper
```

Đó là toàn bộ concrete repository — 3 dòng code. CRUD đã có sẵn từ `BaseMongoRepository`.

#### 7.2.7 Controller

```python
# data_loader/controller/loader_controller.py
from building_block.domain.response import Response
from building_block.domain.value_objects import FileSource
from data_loader.application.command_handlers.load_files_handler import LoadFilesCommandHandler
from data_loader.application.commands.load_files_command import LoadFilesCommand
from data_loader.application.queries.get_download_result_query import (
    DownloadResultView,
    GetDownloadResultQuery,
)
from data_loader.application.query_handlers.get_download_result_handler import GetDownloadResultQueryHandler


class LoaderController:
    """Điều phối loader pipeline. Không chứa business logic."""

    def __init__(
        self,
        load_handler: LoadFilesCommandHandler,
        result_query_handler: GetDownloadResultQueryHandler,
    ):
        self._load_handler = load_handler
        self._result_query_handler = result_query_handler

    async def run(self, run_id: str, source: str, dest_path: str, **kwargs) -> Response[None]:
        command = LoadFilesCommand(
            run_id=run_id,
            source=FileSource(source),
            dest_path=dest_path,
            kwargs=kwargs,
        )
        return await self._load_handler.handle(command)

    async def get_result(self, run_id: str) -> Response[DownloadResultView]:
        return await self._result_query_handler.handle(GetDownloadResultQuery(run_id=run_id))
```

---

### 7.3 Xây `data_processing`

#### 7.3.1 Domain handlers — Chain of Responsibility

```python
# data_processing/domain/handlers/base_handler.py
from abc import ABC, abstractmethod
from typing import Optional

from data_processing.domain.models.processed_data import ProcessedData


class BaseProcessingHandler(ABC):
    def __init__(self):
        self._next: Optional["BaseProcessingHandler"] = None

    def set_next(self, handler: "BaseProcessingHandler") -> "BaseProcessingHandler":
        self._next = handler
        return handler

    @abstractmethod
    def _process(self, data: ProcessedData) -> ProcessedData: ...

    def handle(self, data: ProcessedData) -> ProcessedData:
        result = self._process(data)
        if self._next is not None:
            return self._next.handle(result)
        return result
```

```python
# data_processing/domain/handlers/separate_data_handler.py
from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData
from data_processing.domain.ports.raw_data_repository import IRawDataRepository


class SeparateDataHandler(BaseProcessingHandler):
    """Tách raw data sang storage riêng. Nhận `IRawDataRepository` qua constructor."""

    def __init__(self, raw_data_repo: IRawDataRepository):
        super().__init__()
        self._raw_data_repo = raw_data_repo

    def _process(self, data: ProcessedData) -> ProcessedData:
        # Tách phần raw -> raw_data_repo.save
        # Trả lại ProcessedData đã được tỉa cho bước sau
        ...
```

#### 7.3.2 Pipeline factory — full chain

```python
# data_processing/application/pipeline_factory/hscode_pipeline_factory.py
from dataclasses import dataclass
from pathlib import Path

from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.handlers.group_by_buyer_handler import GroupByBuyerByAddressHandler
from data_processing.domain.handlers.saving_handler import SavingHandler
from data_processing.domain.handlers.separate_data_handler import SeparateDataHandler
from data_processing.domain.handlers.validation_handler import ValidationHandler
from data_processing.domain.ports.raw_data_repository import IRawDataRepository


@dataclass(frozen=True)
class ExportConfig:
    export_dir: Path
    count_threshold: int
    count_column: str


def build_hscode_pipeline(
    raw_data_repo: IRawDataRepository,
    export_config: ExportConfig,
) -> BaseProcessingHandler:
    """Build chain: Validation → Group → Separate → Saving.

    `build_hscode_pipeline` chỉ nhận Port interfaces, không nhận concrete implementations.
    """
    saving = SavingHandler(
        export_dir=export_config.export_dir,
        count_threshold=export_config.count_threshold,
        count_column=export_config.count_column,
    )

    separate = SeparateDataHandler(raw_data_repo=raw_data_repo)
    separate.set_next(saving)

    group = GroupByBuyerByAddressHandler()
    group.set_next(separate)

    validation = ValidationHandler()
    validation.set_next(group)

    return validation
```

#### 7.3.3 Command, Query, Handlers

```python
# data_processing/application/commands/process_files_command.py
from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessFilesCommand:
    run_id: str
    files: list[dict]      # [{"file_id": str, "local_path": str}]
    execution_date: str


# data_processing/application/command_handlers/process_files_handler.py
from building_block.domain.response import Response
from data_processing.application.commands.process_files_command import ProcessFilesCommand
from data_processing.application.ports.processing_result_repository import IProcessingResultRepository
from data_processing.domain.handlers.base_handler import BaseProcessingHandler
from data_processing.domain.models.processed_data import ProcessedData


class ProcessFilesCommandHandler:
    def __init__(
        self,
        pipeline: BaseProcessingHandler,
        result_repo: IProcessingResultRepository,
    ):
        self._pipeline = pipeline
        self._result_repo = result_repo

    async def handle(self, command: ProcessFilesCommand) -> Response[None]:
        try:
            for file in command.files:
                data = ProcessedData(
                    file_id=file["file_id"],
                    local_path=file["local_path"],
                )
                result = self._pipeline.handle(data)
                save_resp = await self._result_repo.save(command.run_id, result)
                if save_resp.is_error:
                    return Response.error(message=f"Save result failed: {save_resp.message}")
        except Exception as exc:
            return Response.error(message=f"Processing failed: {exc}")

        return Response.ok(message=f"Processed {len(command.files)} files")


# data_processing/application/queries/get_processing_result_query.py
from dataclasses import dataclass


@dataclass(frozen=True)
class GetProcessingResultQuery:
    run_id: str


@dataclass(frozen=True)
class ProcessingResultView:
    run_id: str
    total: int
    success: int
    failed: int
    files: list[dict]
    errors: list[str]


# data_processing/application/query_handlers/get_processing_result_handler.py
from building_block.domain.response import Response
from data_processing.application.ports.processing_result_repository import IProcessingResultRepository
from data_processing.application.queries.get_processing_result_query import (
    GetProcessingResultQuery,
    ProcessingResultView,
)


class GetProcessingResultQueryHandler:
    def __init__(self, result_repo: IProcessingResultRepository):
        self._result_repo = result_repo

    async def handle(self, query: GetProcessingResultQuery) -> Response[ProcessingResultView]:
        return await self._result_repo.get_view(query.run_id)
```

#### 7.3.4 Concrete repository — chọn backend tự do

Vì hệ thống có sẵn `BaseMongoRepository` và `BaseSqlRepository`, concrete repo có thể chọn backend phù hợp. Ví dụ raw data đi PostgreSQL (vì lưu lượng lớn, cần SQL query):

```python
# data_processing/infrastructure/repositories/raw_data_repository.py
from building_block.infrastructure.persistence.sql.base_sql_repository import BaseSqlRepository
from data_processing.domain.models.raw_data import RawData
from data_processing.infrastructure.repositories.mappers.raw_data_mapper import RawDataMapper
from data_processing.infrastructure.persistence.models.raw_data_row import RawDataRow


class RawDataRepository(BaseSqlRepository[RawData]):
    model = RawDataRow
    mapper = RawDataMapper
```

Còn processing result đi MongoDB (vì document linh hoạt):

```python
# data_processing/infrastructure/repositories/processing_result_repository.py
from building_block.infrastructure.persistence.mongo.base_mongo_repository import BaseMongoRepository
from data_processing.domain.models.processing_result import ProcessingResult
from data_processing.infrastructure.repositories.mappers.processing_result_mapper import ProcessingResultMapper


class ProcessingResultRepository(BaseMongoRepository[ProcessingResult]):
    collection_name = "processing_results"
    mapper = ProcessingResultMapper
```

#### 7.3.5 Controller

```python
# data_processing/controller/processing_controller.py
from building_block.domain.response import Response
from data_processing.application.command_handlers.process_files_handler import ProcessFilesCommandHandler
from data_processing.application.commands.process_files_command import ProcessFilesCommand
from data_processing.application.queries.get_processing_result_query import (
    GetProcessingResultQuery,
    ProcessingResultView,
)
from data_processing.application.query_handlers.get_processing_result_handler import GetProcessingResultQueryHandler


class ProcessingController:
    def __init__(
        self,
        process_handler: ProcessFilesCommandHandler,
        result_query_handler: GetProcessingResultQueryHandler,
    ):
        self._process_handler = process_handler
        self._result_query_handler = result_query_handler

    async def run(self, run_id: str, files: list[dict], execution_date: str) -> Response[None]:
        cmd = ProcessFilesCommand(run_id=run_id, files=files, execution_date=execution_date)
        return await self._process_handler.handle(cmd)

    async def get_result(self, run_id: str) -> Response[ProcessingResultView]:
        return await self._result_query_handler.handle(GetProcessingResultQuery(run_id=run_id))
```

---

## 8. Composition Root

`composition_root/container.py` là **nơi duy nhất** trong hệ thống biết về tất cả concrete implementations. Không file nào khác được phép import concrete class từ infrastructure.

```python
# composition_root/container.py
from pathlib import Path

from building_block.domain.response import Response
from building_block.domain.value_objects import FileSource
from building_block.infrastructure.persistence.mongo.client import MongoDBClient
from building_block.settings.google_drive_setting import GoogleDriveSetting
from building_block.settings.mongo_setting import MongoSetting
from building_block.settings.s3_setting import S3Setting

# data_loader wiring
from data_loader.application.command_handlers.load_files_handler import LoadFilesCommandHandler
from data_loader.application.query_handlers.get_download_result_handler import GetDownloadResultQueryHandler
from data_loader.controller.loader_controller import LoaderController
from data_loader.domain.services.file_dispatcher import FileDispatcher
from data_loader.infrastructure.downloaders.api_downloader import ApiDownloader
from data_loader.infrastructure.downloaders.google_drive_downloader import GoogleDriveDownloader
from data_loader.infrastructure.downloaders.s3_downloader import S3Downloader
from data_loader.infrastructure.repositories.download_result_repository import DownloadResultRepository
from data_loader.infrastructure.repositories.google_drive_file_repository import GoogleDriveFileRepository
from data_loader.infrastructure.services.google_drive_service import GoogleDriveService
from data_loader.infrastructure.services.http_api_service import HTTPAPIService
from data_loader.infrastructure.services.s3_service import S3Service

# data_processing wiring
from data_processing.application.command_handlers.process_files_handler import ProcessFilesCommandHandler
from data_processing.application.pipeline_factory.hscode_pipeline_factory import (
    ExportConfig,
    build_hscode_pipeline,
)
from data_processing.application.query_handlers.get_processing_result_handler import GetProcessingResultQueryHandler
from data_processing.controller.processing_controller import ProcessingController
from data_processing.infrastructure.repositories.processing_result_repository import ProcessingResultRepository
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


def build_processing_controller(mongo: MongoDBClient, sql_session) -> ProcessingController:
    raw_data_repo = RawDataRepository(sql_session)
    export_config = ExportConfig(
        export_dir=Path("output/export"),
        count_threshold=10,
        count_column="buyer_count",
    )
    pipeline = build_hscode_pipeline(raw_data_repo=raw_data_repo, export_config=export_config)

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
    sql_session,
    **kwargs,
) -> Response[None]:
    """Entry point cho Airflow DAG hoặc script CLI."""
    mongo = MongoDBClient(MongoSetting())

    loader_ctrl = build_loader_controller(mongo)
    processing_ctrl = build_processing_controller(mongo, sql_session)

    # Step 1: Load (Command)
    load_resp = await loader_ctrl.run(run_id=run_id, source=source, dest_path=dest_path, **kwargs)
    if load_resp.is_error:
        return Response.error(message=f"Load step failed: {load_resp.message}")

    # Step 2: Query successful files
    result_resp = await loader_ctrl.get_result(run_id=run_id)
    if result_resp.is_error or result_resp.data is None:
        return Response.error(message=f"Cannot fetch loader result: {result_resp.message}")

    # Step 3: Process (Command)
    return await processing_ctrl.run(
        run_id=run_id,
        files=result_resp.data.files,
        execution_date=execution_date,
    )
```

---

## 9. Thứ tự thực hiện & Checklist

### Sprint 1 — `building_block` (foundation, 2-3 ngày)

```
[ ] Tạo building_block/domain/response.py với Response[T] + ResponseStatus
[ ] Tạo building_block/domain/value_objects.py (FileSource, FileDownloadStatus, ProcessingStatus)
[ ] Tạo building_block/domain/base_model.py (CustomBaseModel)
[ ] Tạo building_block/infrastructure/persistence/base_repository.py (BaseRepository[T] abstract)
[ ] Tạo building_block/infrastructure/persistence/mongo/client.py + base_mongo_repository.py
[ ] Tạo building_block/infrastructure/persistence/sql/engine.py + base_sql_repository.py
[ ] Tạo building_block/settings/* cho Mongo, Postgres, GoogleDrive, GoogleAI, S3
[ ] Tạo building_block/loggings/logger.py
[ ] Unit test: BaseMongoRepository CRUD với fake collection; BaseSqlRepository CRUD với in-memory SQLite
```

### Sprint 2 — `data_loader` (3-4 ngày)

```
[ ] Tạo data_loader/domain/models/* (BaseFileModel + concrete file models, không có mapping)
[ ] Tạo data_loader/domain/ports/* (IDownloader, IFileRepository)
[ ] Tạo data_loader/domain/services/file_dispatcher.py (chỉ biết Port)
[ ] Tạo data_loader/application/{commands,command_handlers,queries,query_handlers,ports}/*
[ ] Tạo data_loader/infrastructure/downloaders/* (implement IDownloader)
[ ] Tạo data_loader/infrastructure/services/* (Google Drive, S3, HTTP API)
[ ] Tạo data_loader/infrastructure/repositories/* kế thừa BaseMongoRepository + mappers
[ ] Tạo data_loader/controller/loader_controller.py
[ ] Unit test: FileDispatcher với mock IDownloader; LoadFilesCommandHandler với fake repo
```

### Sprint 3 — `data_processing` (3-4 ngày)

```
[ ] Tạo data_processing/domain/models/* (ProcessedData, RawData)
[ ] Tạo data_processing/domain/handlers/* (chain đầy đủ từ đầu)
[ ] Tạo data_processing/domain/ports/raw_data_repository.py
[ ] Tạo data_processing/application/{commands,command_handlers,queries,query_handlers,ports,pipeline_factory}/*
[ ] build_hscode_pipeline() trả chain: Validation → Group → Separate → Saving
[ ] Tạo data_processing/infrastructure/repositories/* (mix BaseMongoRepository + BaseSqlRepository tuỳ entity)
[ ] Tạo data_processing/infrastructure/services/* (AI cleaner, buyer mapping)
[ ] Tạo data_processing/controller/processing_controller.py
[ ] Unit test: từng handler trong chain; ProcessFilesCommandHandler với fake pipeline
```

### Sprint 4 — Composition Root + tests E2E (2-3 ngày)

```
[ ] Tạo composition_root/container.py với build_loader_controller, build_processing_controller, run_full_pipeline
[ ] Integration test: full pipeline với fake external services (Google Drive, S3, AI)
[ ] Integration test: query handlers trả View đúng sau khi command handler chạy
[ ] Smoke test: Airflow DAG hoặc CLI script gọi run_full_pipeline → kiểm tra Response.is_ok
```

### Sprint 5 — Hardening (song song với 3-4, 2 ngày)

```
[ ] Coverage tối thiểu 80% cho domain + application layer
[ ] Logger được inject vào từng handler, bật correlation id theo run_id
[ ] Health check endpoint / health check function gọi BaseMongoRepository.list({}) để kiểm DB
[ ] README cập nhật flow gọi composition_root.run_full_pipeline
```

---

### Checklist xác nhận (chạy sau khi xong)

#### Clean Architecture
- [ ] Không có file nào trong `domain/` import từ `infrastructure/`
- [ ] Không có file nào trong `domain/` import từ `application/`
- [ ] Không có domain model nào chứa `to_document()` / `from_document()` (mapping nằm ở Mapper)
- [ ] Tất cả external dependency (DB, HTTP, File) đều đứng sau một Port (Protocol/Interface)
- [ ] `building_block/domain/` không import bất kỳ library infrastructure nào (pymongo, motor, sqlalchemy, boto3, requests, google-api)

#### CQRS
- [ ] Mọi Command Handler trả `Response[None]` — không trả domain data
- [ ] Mọi Query Handler trả `Response[ViewModel]` — không gây side-effect
- [ ] View Model (Read Model) tách biệt khỏi Domain Model
- [ ] Airflow DAG / caller script chỉ gọi Controller — không gọi trực tiếp Handler hay Service

#### Repository Pattern
- [ ] `BaseRepository[T]` là abstract, định nghĩa đủ 5 CRUD method, mỗi method trả `Response[T]`
- [ ] `BaseMongoRepository[T]` và `BaseSqlRepository[T]` đều kế thừa `BaseRepository[T]` và implement đầy đủ CRUD
- [ ] Mọi concrete repository kế thừa đúng base (Mongo/SQL), KHÔNG viết lại signature CRUD
- [ ] Mỗi concrete repository có Mapper riêng (entity ↔ document/row)

#### Generic Response
- [ ] `Response[T]` định nghĩa tại `building_block/domain/response.py`
- [ ] Có `Response.ok()` và `Response.error()` factory; có `is_ok` / `is_error` property
- [ ] Repository, Command Handler, Query Handler, Controller đều dùng `Response[T]` ở ranh giới
- [ ] Domain Service nội bộ vẫn dùng raw type + exception (không bọc `Response`)

#### FileDispatcher
- [ ] `FileDispatcher` không import bất kỳ concrete Downloader nào
- [ ] Việc đăng ký Downloader chỉ xảy ra trong `composition_root/container.py`

#### Pipeline Factory
- [ ] `build_hscode_pipeline()` trả về chain đầy đủ: `Validation → Group → Separate → Saving`
- [ ] `SeparateDataHandler` nhận `IRawDataRepository` qua constructor injection
- [ ] `build_hscode_pipeline()` nhận Port interfaces, không nhận concrete implementations

#### Module structure
- [ ] Mỗi module có đủ 4 sub-folder: `controller/`, `domain/`, `application/`, `infrastructure/`
- [ ] `controller/` không chứa business logic
- [ ] `composition_root/container.py` là nơi duy nhất import từ cả `infrastructure` và `domain/application`

#### Dependency graph

```
building_block/domain          ← không phụ thuộc ai
building_block/infrastructure  ← phụ thuộc building_block/domain
building_block/settings        ← độc lập (Pydantic Settings)
data_loader/domain             ← phụ thuộc building_block/domain
data_loader/application        ← phụ thuộc data_loader/domain + building_block/domain
data_loader/infrastructure     ← phụ thuộc data_loader/domain + data_loader/application/ports + building_block/infrastructure
data_loader/controller         ← phụ thuộc data_loader/application
data_processing/*              ← tương tự data_loader
composition_root               ← phụ thuộc tất cả (đây là điểm duy nhất được phép)
```

---

*Tài liệu này được tạo để hỗ trợ team xây dựng hệ thống `STSDataIngestion` greenfield. Mọi quyết định kiến trúc lớn (đổi pattern, thêm layer, đổi backend persistence) cần được review bởi Senior Engineer trước khi merge vào `main`.*
