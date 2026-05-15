from __future__ import annotations

import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class KosisApiError(RuntimeError):
    """Raised when the KOSIS API cannot be reached or decoded."""


class KosisClient:
    BASE_URL = "https://kosis.kr/openapi"

    def __init__(self, api_key: str, timeout: float = 20.0) -> None:
        if not api_key:
            raise ValueError("KOSIS API key is required.")
        self.api_key = api_key
        self.timeout = timeout

    def get_statistics_list(
        self,
        parent_list_id: str,
        vw_cd: str = "MT_ZTITLE",
    ) -> list[dict[str, Any]]:
        params = {
            "method": "getList",
            "apiKey": self.api_key,
            "vwCd": vw_cd,
            "parentListId": parent_list_id,
            "format": "json",
        }
        data = self._get_json("/statisticsList.do", params)
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
        if isinstance(data, dict):
            for key in ("list", "data", "items", "result"):
                value = data.get(key)
                if isinstance(value, list):
                    return [item for item in value if isinstance(item, dict)]
        raise KosisApiError(f"Unexpected statistics list response shape: {type(data).__name__}")

    def get_table_meta(
        self,
        org_id: str,
        tbl_id: str,
        meta_type: str,
    ) -> Any:
        params = {
            "method": "getMeta",
            "type": meta_type,
            "apiKey": self.api_key,
            "orgId": org_id,
            "tblId": tbl_id,
            "format": "json",
        }
        return self._get_json("/statisticsData.do", params)

    def get_statistics_explanation(
        self,
        stat_id: str,
        meta_item: str = "All",
    ) -> Any:
        params = {
            "method": "getList",
            "apiKey": self.api_key,
            "statId": stat_id,
            "metaItm": meta_item,
            "format": "json",
        }
        return self._get_json("/statisticsExplData.do", params)

    def _get_json(self, path: str, params: dict[str, str]) -> Any:
        url = f"{self.BASE_URL}{path}?{urlencode(params)}"
        request = Request(url, headers={"Accept": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = response.read().decode("utf-8-sig")
        except HTTPError as exc:
            raise KosisApiError(f"KOSIS API returned HTTP {exc.code}: {url}") from exc
        except URLError as exc:
            raise KosisApiError(f"KOSIS API request failed: {exc.reason}") from exc

        data = _loads_kosis_json(payload)
        _raise_for_kosis_error(data)
        return data


def _loads_kosis_json(payload: str) -> Any:
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        pass

    # Some KOSIS endpoints return JavaScript-object-like payloads even with
    # format=json, for example: [{LIST_NM:"...",LIST_ID:"B11"}].
    normalized = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', payload)
    try:
        return json.loads(normalized)
    except json.JSONDecodeError as exc:
        raise KosisApiError(f"KOSIS API returned non-JSON payload: {payload[:200]}") from exc


def _raise_for_kosis_error(data: Any) -> None:
    if not isinstance(data, dict):
        return
    error_code = data.get("err")
    error_message = data.get("errMsg")
    if error_code or error_message:
        message = str(error_message or "KOSIS API returned an error.")
        if error_code:
            message = f"{message} (err={error_code})"
        raise KosisApiError(message)
