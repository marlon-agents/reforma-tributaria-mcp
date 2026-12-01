"""Cliente HTTP fino para a API oficial calculadora-rtc-regime-regular."""
from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://localhost:8080/api/calculadora"


class RtcApiError(Exception):
    """Erro devolvido (ou não alcançável) pela API da calculadora."""


class RtcClient:
    def __init__(self, base_url: str | None = None, timeout: float = 30.0):
        self.base_url = (base_url or os.environ.get("RTC_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout

    def request(self, method: str, path: str, *, params: dict | None = None,
                json: Any = None, content: str | None = None,
                headers: dict | None = None) -> dict:
        params = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            r = httpx.request(method, self.base_url + path, params=params, json=json,
                              content=content, headers=headers, timeout=self.timeout)
        except httpx.HTTPError as e:
            raise RtcApiError(
                f"Não consegui falar com a calculadora em {self.base_url} ({e.__class__.__name__}). "
                "Suba a API oficial (perfil offline) ou defina RTC_BASE_URL."
            ) from e
        try:
            body: Any = r.json()
        except ValueError:
            body = r.text
        warning = r.headers.get("x-warning-dados-simulados")
        out: dict = {"status": r.status_code, "ok": r.status_code < 400, "dados": body}
        if warning:
            out["aviso_dados_simulados"] = warning
        return out
