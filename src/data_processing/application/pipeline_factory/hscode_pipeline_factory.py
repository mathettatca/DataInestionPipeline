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
    """Build chain: Validation -> Group -> Separate -> Saving."""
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
