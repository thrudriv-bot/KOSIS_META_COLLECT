from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kosis_meta_mcp.collector import StatisticsTableCollector


class FakeClient:
    def __init__(self, responses: dict[str, list[dict[str, Any]]]) -> None:
        self.responses = responses

    def get_statistics_list(self, parent_list_id: str, vw_cd: str) -> list[dict[str, Any]]:
        return self.responses.get(parent_list_id, [])


class StatisticsTableCollectorTest(unittest.TestCase):
    def test_collect_walks_child_lists_and_deduplicates_tables(self) -> None:
        client = FakeClient(
            {
                "D_2": [
                    {"LIST_ID": "B11", "LIST_NM": "child one"},
                    {"LIST_ID": "B12", "LIST_NM": "child two"},
                ],
                "B11": [
                    {
                        "ORG_ID": "101",
                        "TBL_ID": "DT_1",
                        "STAT_ID": "1962009",
                        "TBL_NM": "table one",
                    }
                ],
                "B12": [
                    {
                        "ORG_ID": "101",
                        "TBL_ID": "DT_1",
                        "STAT_ID": "1962009",
                        "TBL_NM": "duplicate table one",
                    },
                    {
                        "ORG_ID": "102",
                        "TBL_ID": "DT_2",
                        "STAT_ID": "1962010",
                        "TBL_NM": "table two",
                    },
                ],
            }
        )

        result = StatisticsTableCollector(client).collect("D_2")

        self.assertEqual(result.parent_list_id, "D_2")
        self.assertEqual(len(result.tables), 2)
        self.assertEqual(
            [(table.org_id, table.tbl_id) for table in result.tables],
            [
                ("101", "DT_1"),
                ("102", "DT_2"),
            ],
        )
        self.assertEqual(result.tables[0].list_path, "D_2 > B11(child one)")
        self.assertEqual(result.errors, [])


if __name__ == "__main__":
    unittest.main()
