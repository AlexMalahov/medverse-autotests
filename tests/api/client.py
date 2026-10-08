"""HTTP-клиент для MedVerse."""
from typing import Any

import requests
from requests import Response

from config.settings import settings
from tests.api.endpoints import MedVerseEndpoints
from utils.logger import log


class MedVerseClient:
    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        access_token: str | None = None,
    ) -> None:
        self.base_url = (base_url or settings.base_url).rstrip("/")
        self.api_key = api_key or settings.medverse_api_key
        self.access_token = access_token
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def set_access_token(self, token: str | None) -> None:
        self.access_token = token

    def set_api_key(self, key: str | None) -> None:
        self.api_key = key

    def _build_url(self, path: str, **path_params: Any) -> str:
        if path_params:
            path = path.format(**path_params)
        return f"{self.base_url}{path}"

    def _headers(self, use_bearer: bool = True, use_api_key: bool = False) -> dict:
        headers: dict[str, str] = {}
        if use_api_key and self.api_key:
            headers["x_api_key"] = self.api_key
        if use_bearer and self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    def _log(self, method: str, url: str, **kw) -> None:
        log.info("-> %s %s", method.upper(), url)
        if kw.get("json") is not None:
            log.debug("   body: %s", kw["json"])
        if kw.get("params"):
            log.debug("   params: %s", kw["params"])

    def _log_response(self, resp: Response) -> None:
        log.info("<- %s %s", resp.status_code, resp.url)
        try:
            log.debug("   resp: %s", resp.json())
        except ValueError:
            log.debug("   resp (text): %s", resp.text[:500])

    def request(
        self,
        method: str,
        path: str,
        *,
        use_bearer: bool = True,
        use_api_key: bool = False,
        **kwargs: Any,
    ) -> Response:
        url = self._build_url(path, **kwargs.pop("path_params", {}))
        headers = self._headers(use_bearer=use_bearer, use_api_key=use_api_key)
        headers.update(kwargs.pop("headers", {}))

        self._log(method, url, **kwargs)
        resp = self.session.request(
            method=method,
            url=url,
            headers=headers,
            timeout=settings.http_timeout,
            **kwargs,
        )
        self._log_response(resp)
        return resp

    def get(self, path: str, **kw) -> Response:
        return self.request("GET", path, **kw)

    def post(self, path: str, **kw) -> Response:
        return self.request("POST", path, **kw)

    def patch(self, path: str, **kw) -> Response:
        return self.request("PATCH", path, **kw)

    def delete(self, path: str, **kw) -> Response:
        return self.request("DELETE", path, **kw)

    def put(self, path: str, **kw) -> Response:
        return self.request("PUT", path, **kw)

    def login(self, email: str, password: str) -> Response:
        payload = {"email": email, "password": password}
        resp = self.post(
            MedVerseEndpoints.AUTH_USER,
            json=payload,
            use_bearer=False,
        )
        if resp.status_code == 200:
            tokens = resp.json()
            self.set_access_token(tokens.get("access_token"))
        return resp