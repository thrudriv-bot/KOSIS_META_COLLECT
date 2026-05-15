from __future__ import annotations

import argparse
import json
import os
import sys

from .client import KosisClient
from .collector import StatisticsTableCollector


def main() -> None:
    _configure_stdout()
    parser = argparse.ArgumentParser(
        description="Collect KOSIS statistics table IDs under a statistics list code."
    )
    parser.add_argument("parent_list_id", help="KOSIS parent list ID, for example D_2")
    parser.add_argument("--api-key", default=os.getenv("KOSIS_API_KEY", ""))
    parser.add_argument("--vw-cd", default="MT_ZTITLE")
    parser.add_argument("--max-depth", type=int, default=30)
    parser.add_argument("--summary", action="store_true", help="Print only counts and sample rows.")
    args = parser.parse_args()

    client = KosisClient(api_key=args.api_key)
    collector = StatisticsTableCollector(
        client=client,
        vw_cd=args.vw_cd,
        max_depth=args.max_depth,
    )
    result = collector.collect(args.parent_list_id)
    output = result.to_dict()
    if args.summary:
        output = {
            "parent_list_id": result.parent_list_id,
            "count": len(result.tables),
            "sample_tables": [table.to_dict() for table in result.tables[:5]],
            "error_count": len(result.errors),
            "sample_errors": [error.to_dict() for error in result.errors[:5]],
        }
    print(json.dumps(output, ensure_ascii=False, indent=2))


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    main()
