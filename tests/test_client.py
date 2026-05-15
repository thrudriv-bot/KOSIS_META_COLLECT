from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kosis_meta_mcp.client import KosisApiError, _loads_kosis_json, _raise_for_kosis_error


class KosisJsonLoaderTest(unittest.TestCase):
    def test_loads_kosis_javascript_object_payload(self) -> None:
        payload = '[{LIST_NM:"경제활동인구총괄",LIST_ID:"B11",VW_CD:"MT_ZTITLE"}]'

        result = _loads_kosis_json(payload)

        self.assertEqual(
            result,
            [{"LIST_NM": "경제활동인구총괄", "LIST_ID": "B11", "VW_CD": "MT_ZTITLE"}],
        )

    def test_raises_for_kosis_error_payload(self) -> None:
        with self.assertRaises(KosisApiError):
            _raise_for_kosis_error({"err": "30", "errMsg": "데이터가 존재하지 않습니다."})


if __name__ == "__main__":
    unittest.main()
