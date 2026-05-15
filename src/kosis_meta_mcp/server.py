from __future__ import annotations

import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from .client import KosisClient
from .collector import (
    StatisticsExplanationCollector,
    StatisticsTable,
    StatisticsTableCollector,
    TableMetaCollector,
)
from .workflow import collect_and_export_excel


mcp = FastMCP("kosis-meta-mcp")


@mcp.tool()
def kosis_collect_tables(
    parent_list_id: str,
    api_key: str | None = None,
    vw_cd: str = "MT_ZTITLE",
    max_depth: int = 30,
) -> dict[str, Any]:
    """Collect all KOSIS statistics tables under a statistics list code."""
    resolved_api_key = api_key or os.getenv("KOSIS_API_KEY", "")
    client = KosisClient(api_key=resolved_api_key)
    collector = StatisticsTableCollector(
        client=client,
        vw_cd=vw_cd,
        max_depth=max_depth,
    )
    return collector.collect(parent_list_id).to_dict()


@mcp.tool()
def kosis_collect_table_meta(
    org_id: str,
    tbl_id: str,
    api_key: str | None = None,
    meta_types: list[str] | None = None,
    stat_id: str | None = None,
    table_name: str | None = None,
) -> dict[str, Any]:
    """Collect KOSIS metadata for one statistics table."""
    resolved_api_key = api_key or os.getenv("KOSIS_API_KEY", "")
    client = KosisClient(api_key=resolved_api_key)
    collector = TableMetaCollector(client=client, meta_types=meta_types)
    return collector.collect_table(
        org_id=org_id,
        tbl_id=tbl_id,
        stat_id=stat_id,
        table_name=table_name,
    ).to_dict()


@mcp.tool()
def kosis_collect_tables_meta(
    tables: list[dict[str, Any]],
    api_key: str | None = None,
    meta_types: list[str] | None = None,
    max_tables: int | None = None,
) -> dict[str, Any]:
    """Collect KOSIS metadata for table rows returned by kosis_collect_tables."""
    resolved_api_key = api_key or os.getenv("KOSIS_API_KEY", "")
    selected_tables = tables[:max_tables] if max_tables is not None else tables
    parsed_tables = [
        StatisticsTable(
            org_id=str(table["org_id"]),
            tbl_id=str(table["tbl_id"]),
            stat_id=str(table["stat_id"]) if table.get("stat_id") else None,
            table_name=str(table["table_name"]) if table.get("table_name") else None,
            list_path=str(table["list_path"]) if table.get("list_path") else None,
            raw=table.get("raw") if isinstance(table.get("raw"), dict) else {},
        )
        for table in selected_tables
    ]
    client = KosisClient(api_key=resolved_api_key)
    collector = TableMetaCollector(client=client, meta_types=meta_types)
    return collector.collect_tables(parsed_tables).to_dict()


@mcp.tool()
def kosis_collect_statistics_explanation(
    stat_id: str = "1962002",
    api_key: str | None = None,
    meta_item: str = "All",
    org_id: str | None = None,
    tbl_id: str | None = None,
    table_name: str | None = None,
) -> dict[str, Any]:
    """Collect KOSIS statistics explanation metadata for one statId."""
    resolved_api_key = api_key or os.getenv("KOSIS_API_KEY", "")
    client = KosisClient(api_key=resolved_api_key)
    collector = StatisticsExplanationCollector(client=client, meta_item=meta_item)
    return collector.collect_statistic(
        stat_id=stat_id,
        org_id=org_id,
        tbl_id=tbl_id,
        table_name=table_name,
    ).to_dict()


@mcp.tool()
def kosis_collect_tables_explanations(
    tables: list[dict[str, Any]],
    api_key: str | None = None,
    meta_item: str = "All",
    max_statistics: int | None = None,
) -> dict[str, Any]:
    """Collect KOSIS statistics explanations for statIds in table rows."""
    resolved_api_key = api_key or os.getenv("KOSIS_API_KEY", "")
    parsed_tables = [
        StatisticsTable(
            org_id=str(table["org_id"]) if table.get("org_id") else "",
            tbl_id=str(table["tbl_id"]) if table.get("tbl_id") else "",
            stat_id=str(table["stat_id"]) if table.get("stat_id") else None,
            table_name=str(table["table_name"]) if table.get("table_name") else None,
            list_path=str(table["list_path"]) if table.get("list_path") else None,
            raw=table.get("raw") if isinstance(table.get("raw"), dict) else {},
        )
        for table in tables
    ]
    if max_statistics is not None:
        seen: set[str] = set()
        limited_tables: list[StatisticsTable] = []
        for table in parsed_tables:
            if not table.stat_id:
                continue
            if table.stat_id in seen:
                continue
            seen.add(table.stat_id)
            limited_tables.append(table)
            if len(limited_tables) >= max_statistics:
                break
        parsed_tables = limited_tables

    client = KosisClient(api_key=resolved_api_key)
    collector = StatisticsExplanationCollector(client=client, meta_item=meta_item)
    return collector.collect_tables(parsed_tables).to_dict()


@mcp.tool()
def kosis_collect_meta_excel(
    parent_list_id: str,
    api_key: str | None = None,
    output_path: str | None = None,
    output_dir: str = "output",
    vw_cd: str = "MT_ZTITLE",
    max_depth: int = 30,
    meta_types: list[str] | None = None,
    meta_item: str = "All",
    max_tables: int | None = None,
    max_statistics: int | None = None,
) -> dict[str, Any]:
    """Collect KOSIS tables, table metadata, explanations, and export them to Excel."""
    resolved_api_key = api_key or os.getenv("KOSIS_API_KEY", "")
    return collect_and_export_excel(
        api_key=resolved_api_key,
        parent_list_id=parent_list_id,
        output_path=output_path,
        output_dir=output_dir,
        vw_cd=vw_cd,
        max_depth=max_depth,
        meta_types=meta_types,
        meta_item=meta_item,
        max_tables=max_tables,
        max_statistics=max_statistics,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
