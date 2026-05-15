from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kosis_meta_mcp.collector import StatisticsExplanationCollector, StatisticsTable


class FakeExplanationClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def get_statistics_explanation(self, stat_id: str, meta_item: str = "All") -> Any:
        self.calls.append((stat_id, meta_item))
        return [{"STAT_ID": stat_id, "META_ITM": meta_item}]


class StatisticsExplanationCollectorTest(unittest.TestCase):
    def test_collects_single_statistic_explanation(self) -> None:
        client = FakeExplanationClient()
        collector = StatisticsExplanationCollector(client, meta_item="All")

        result = collector.collect_statistic("1962002", org_id="101", tbl_id="DT_1DA7001S")

        self.assertEqual(result.statistics_count, 1)
        self.assertEqual(result.records[0].stat_id, "1962002")
        self.assertEqual(result.records[0].org_id, "101")
        self.assertEqual(result.records[0].tbl_id, "DT_1DA7001S")
        self.assertEqual(result.records[0].data[0]["STAT_ID"], "1962002")
        self.assertEqual(client.calls, [("1962002", "All")])
        self.assertEqual(result.errors, [])

    def test_collects_explanation_once_from_first_available_stat_id(self) -> None:
        client = FakeExplanationClient()
        collector = StatisticsExplanationCollector(client)

        result = collector.collect_tables(
            [
                StatisticsTable(org_id="101", tbl_id="DT_1", stat_id="1962009"),
                StatisticsTable(org_id="101", tbl_id="DT_2", stat_id="1962009"),
                StatisticsTable(org_id="102", tbl_id="DT_3", stat_id="1962010"),
                StatisticsTable(org_id="103", tbl_id="DT_4"),
            ]
        )

        self.assertEqual(result.statistics_count, 1)
        self.assertEqual(client.calls, [("1962009", "All")])
        self.assertEqual([record.stat_id for record in result.records], ["1962009"])


if __name__ == "__main__":
    unittest.main()
