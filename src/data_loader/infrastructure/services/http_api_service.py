class HTTPAPIService:
    """Wrapper quanh HTTP client (httpx/requests) cho API source."""

    def fetch(self, url: str, method: str = "GET", **kwargs) -> bytes:
        raise NotImplementedError("TODO: gọi httpx.request(...) và trả body bytes")
