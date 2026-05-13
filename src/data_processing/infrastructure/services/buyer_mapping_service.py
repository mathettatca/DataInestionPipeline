class BuyerMappingService:
    """Map tên buyer thô sang tên chuẩn hoá (lookup table hoặc fuzzy match)."""

    def __init__(self, mapping: dict[str, str] | None = None):
        self._mapping = mapping or {}

    def map(self, raw_buyer: str) -> str:
        return self._mapping.get(raw_buyer, raw_buyer)
