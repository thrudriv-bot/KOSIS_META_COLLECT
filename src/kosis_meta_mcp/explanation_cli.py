from __future__ import annotations

import argparse
import json
import os
import sys

from .client import KosisClient
from .collector import StatisticsExplanationCollector


def main() -> None:
    _configure_stdout()
    parser = argparse.ArgumentParser(description="Collect KOSIS explanation metadata for one statistic.")
    parser.add_argument("stat_id", nargs="?", default="1962002", help="KOSIS statistic ID. Defaults to 1962002.")
    parser.add_argument("--api-key", default=os.getenv("KOSIS_API_KEY", ""))
    parser.add_argument("--meta-item", default="All", help="KOSIS metaItm value. Defaults to All.")
    parser.add_argument("--summary", action="store_true", help="Print only counts and sample rows.")
    args = parser.parse_args()

    client = KosisClient(api_key=args.api_key)
    collector = StatisticsExplanationCollector(client=client, meta_item=args.meta_item)
    result = collector.collect_statistic(stat_id=args.stat_id)
    output = result.to_dict()

    if args.summary:
        output = {
            "statistics_count": result.statistics_count,
            "meta_item": result.meta_item,
            "records_count": len(result.records),
            "sample_records": [
                {
                    "stat_id": record.stat_id,
                    "org_id": record.org_id,
                    "tbl_id": record.tbl_id,
                    "meta_item": record.meta_item,
                    "data_type": type(record.data).__name__,
                    "sample_data": record.data[:5] if isinstance(record.data, list) else record.data,
                }
                for record in result.records[:3]
            ],
            "error_count": len(result.errors),
            "sample_errors": [error.to_dict() for error in result.errors[:5]],
        }

    print(json.dumps(output, ensure_ascii=False, indent=2))


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
