from __future__ import annotations

import argparse
import json
import os
import sys

from .workflow import collect_and_export_excel


def main() -> None:
    _configure_stdout()
    parser = argparse.ArgumentParser(
        description="Collect KOSIS tables, metadata, explanations, and export them to Excel."
    )
    parser.add_argument("parent_list_id", help="KOSIS parent list ID, for example D_2")
    parser.add_argument("--api-key", default=os.getenv("KOSIS_API_KEY", ""))
    parser.add_argument("--output-path")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--vw-cd", default="MT_ZTITLE")
    parser.add_argument("--max-depth", type=int, default=30)
    parser.add_argument("--meta-types", nargs="+")
    parser.add_argument("--meta-item", default="All")
    parser.add_argument("--max-tables", type=int)
    parser.add_argument("--max-statistics", type=int)
    args = parser.parse_args()

    result = collect_and_export_excel(
        api_key=args.api_key,
        parent_list_id=args.parent_list_id,
        output_path=args.output_path,
        output_dir=args.output_dir,
        vw_cd=args.vw_cd,
        max_depth=args.max_depth,
        meta_types=args.meta_types,
        meta_item=args.meta_item,
        max_tables=args.max_tables,
        max_statistics=args.max_statistics,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    main()
