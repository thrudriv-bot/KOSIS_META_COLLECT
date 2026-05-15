from __future__ import annotations

import argparse
import json
import os
import sys

from .client import KosisClient
from .collector import TableMetaCollector


def main() -> None:
    _configure_stdout()
    parser = argparse.ArgumentParser(description="Collect KOSIS metadata for one statistics table.")
    parser.add_argument("org_id", help="KOSIS organization ID, for example 101")
    parser.add_argument("tbl_id", help="KOSIS table ID, for example DT_1DA7001")
    parser.add_argument("--api-key", default=os.getenv("KOSIS_API_KEY", ""))
    parser.add_argument(
        "--meta-types",
        nargs="+",
        help="Meta types to fetch. Defaults to TBL ORG PRD ITM CMMT UNIT SOURCE WGT NCD.",
    )
    parser.add_argument("--summary", action="store_true", help="Print only counts and sample rows.")
    args = parser.parse_args()

    client = KosisClient(api_key=args.api_key)
    collector = TableMetaCollector(client=client, meta_types=args.meta_types)
    result = collector.collect_table(org_id=args.org_id, tbl_id=args.tbl_id)
    output = result.to_dict()

    if args.summary:
        output = {
            "tables_count": result.tables_count,
            "meta_types": result.meta_types,
            "records_count": len(result.records),
            "sample_records": [
                {
                    "org_id": record.org_id,
                    "tbl_id": record.tbl_id,
                    "meta_type": record.meta_type,
                    "data_type": type(record.data).__name__,
                    "sample_data": record.data[:3] if isinstance(record.data, list) else record.data,
                }
                for record in result.records[:5]
            ],
            "error_count": len(result.errors),
            "sample_errors": [error.to_dict() for error in result.errors[:5]],
        }

    print(json.dumps(output, ensure_ascii=False, indent=2))


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
