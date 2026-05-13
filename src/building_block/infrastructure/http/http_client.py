from typing import Any


class HttpClient:
    """Thin wrapper quanh HTTP library — placeholder để các infrastructure khác dùng chung.

    Implementation cụ thể (httpx/requests/aiohttp) sẽ được đưa vào khi cần.
    """

    def __init__(self, base_url: str = "", timeout: float = 30.0):
        self._base_url = base_url
        self._timeout = timeout

    def get(self, path: str, **kwargs: Any) -> Any:
        raise NotImplementedError("Wire concrete HTTP backend (httpx/requests) khi cần.")

    def post(self, path: str, **kwargs: Any) -> Any:
        raise NotImplementedError("Wire concrete HTTP backend (httpx/requests) khi cần.")
