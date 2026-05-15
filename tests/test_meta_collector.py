from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kosis_meta_mcp.collector import StatisticsTable, TableMetaCollector


class FakeMetaClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def get_table_meta(self, org_id: str, tbl_id: str, meta_type: str) -> Any:
        self.calls.append((org_id, tbl_id, meta_type))
        return [{"META": meta_type, "ORG_ID": org_id, "TBL_ID": tbl_id}]


class TableMetaCollectorTest(unittest.TestCase):
    def test_collects_requested_meta_types_for_table(self) -> None:
        client = FakeMetaClient()
        collector = TableMetaCollector(client, meta_types=["TBL", "ORG"])

        result = collector.collect_table("101", "DT_1DA7001", stat_id="1962009")

        self.assertEqual(result.tables_count, 1)
        self.assertEqual(result.meta_types, ["TBL", "ORG"])
        self.assertEqual(client.calls, [("101", "DT_1DA7001", "TBL"), ("101", "DT_1DA7001", "ORG")])
        self.assertEqual(len(result.records), 2)
        self.assertEqual(result.records[0].data[0]["META"], "TBL")
        self.assertEqual(result.errors, [])

    def test_collects_multiple_tables(self) -> None:
        client = FakeMetaClient()
        collector = TableMetaCollector(client, meta_types=["NCD"])

        result = collector.collect_tables(
            [
                StatisticsTable(org_id="101", tbl_id="DT_1"),
                StatisticsTable(org_id="102", tbl_id="DT_2"),
            ]
        )

        self.assertEqual(result.tables_count, 2)
        self.assertEqual(len(result.records), 2)
        self.assertEqual(client.calls, [("101", "DT_1", "NCD"), ("102", "DT_2", "NCD")])


if __name__ == "__main__":
    unittest.main()
