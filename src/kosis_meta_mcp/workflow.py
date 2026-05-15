from __future__ import annotations

from pathlib import Path
from typing import Any

from .client import KosisClient
from .collector import (
    StatisticsExplanationCollector,
    StatisticsTableCollector,
    TableMetaCollector,
)
from .excel import ExcelExportResult, default_excel_path, export_kosis_meta_excel


def collect_and_export_excel(
    api_key: str,
    parent_list_id: str,
    output_path: str | None = None,
    output_dir: str | Path = "output",
    vw_cd: str = "MT_ZTITLE",
    max_depth: int = 30,
    meta_types: list[str] | None = None,
    meta_item: str = "All",
    max_tables: int | None = None,
    max_statistics: int | None = None,
) -> dict[str, Any]:
    client = KosisClient(api_key=api_key)

    table_result = StatisticsTableCollector(
        client=client,
        vw_cd=vw_cd,
        max_depth=max_depth,
    ).collect(parent_list_id)

    selected_tables = table_result.tables[:max_tables] if max_tables is not None else table_result.tables

    meta_result = TableMetaCollector(
        client=client,
        meta_types=meta_types,
    ).collect_tables(selected_tables)

    explanation_tables = selected_tables
    if max_statistics is not None:
        seen: set[str] = set()
        limited = []
        for table in selected_tables:
            if not table.stat_id:
                continue
            if table.stat_id in seen:
                continue
            seen.add(table.stat_id)
            limited.append(table)
            if len(limited) >= max_statistics:
                break
        explanation_tables = limited

    explanation_result = StatisticsExplanationCollector(
        client=client,
        meta_item=meta_item,
    ).collect_tables(explanation_tables)

    excel_path = Path(output_path) if output_path else default_excel_path(parent_list_id, output_dir)
    export_result: ExcelExportResult = export_kosis_meta_excel(
        output_path=excel_path,
        tables=selected_tables,
        meta_records=meta_result.records,
        explanation_records=explanation_result.records,
        errors=[*table_result.errors, *meta_result.errors, *explanation_result.errors],
    )

    return {
        **export_result.to_dict(),
        "parent_list_id": parent_list_id,
        "discovered_tables_count": len(table_result.tables),
        "exported_tables_count": len(selected_tables),
    }
