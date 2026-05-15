from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from .collector import (
    CollectionError,
    ExplanationCollectionError,
    MetaCollectionError,
    StatisticsExplanationRecord,
    StatisticsTable,
    TABLE_META_TYPES,
    TableMetaRecord,
)

EXCEL_CELL_LIMIT = 32767


@dataclass(frozen=True)
class ExcelExportResult:
    output_path: str
    tables_count: int
    meta_records_count: int
    explanation_records_count: int
    errors_count: int
    sheets: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "output_path": self.output_path,
            "tables_count": self.tables_count,
            "meta_records_count": self.meta_records_count,
            "explanation_records_count": self.explanation_records_count,
            "errors_count": self.errors_count,
            "sheets": self.sheets,
        }


def export_kosis_meta_excel(
    output_path: str | Path,
    tables: list[StatisticsTable],
    meta_records: list[TableMetaRecord] | None = None,
    explanation_records: list[StatisticsExplanationRecord] | None = None,
    errors: list[CollectionError | MetaCollectionError | ExplanationCollectionError] | None = None,
) -> ExcelExportResult:
    meta_records = meta_records or []
    explanation_records = explanation_records or []
    errors = errors or []

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    item_analysis = _analyze_item_records(meta_records)
    classification_analysis = _analyze_classification_records(meta_records)

    sheets = [
        ("01_공통항목", _item_analysis_rows(item_analysis["common"])),
        ("02_유사항목", _item_analysis_rows(item_analysis["similar"])),
        ("03_유일항목", _item_analysis_rows(item_analysis["unique"])),
        ("04_공통분류", _classification_analysis_rows(classification_analysis["common"])),
        ("05_유사분류", _similar_classification_rows(classification_analysis["similar"])),
        ("06_유일분류", _classification_analysis_rows(classification_analysis["unique"])),
        ("07_통계표경로", _tables_rows(tables)),
        ("08_통계표기본정보", _meta_summary_rows(tables, meta_records)),
        ("09_작성기관", _meta_type_rows(meta_records, "ORG")),
        ("10_수록주기", _meta_type_rows(meta_records, "PRD")),
        ("11_분류항목", _meta_type_rows(meta_records, "ITM")),
        ("12_단위", _meta_type_rows(meta_records, "UNIT")),
        ("13_문의처", _meta_type_rows(meta_records, "SOURCE")),
        ("14_가중치", _meta_type_rows(meta_records, "WGT")),
        ("15_갱신일", _meta_type_rows(meta_records, "NCD")),
        ("16_주석", _comments_rows(meta_records)),
        ("17_통계설명", _explanation_rows(explanation_records)),
        ("18_errors", _error_rows(errors)),
    ]
    _write_xlsx(path, sheets)

    return ExcelExportResult(
        output_path=str(path.resolve()),
        tables_count=len(tables),
        meta_records_count=len(meta_records),
        explanation_records_count=len(explanation_records),
        errors_count=len(errors),
        sheets=[name for name, _rows in sheets],
    )


def default_excel_path(parent_list_id: str, output_dir: str | Path = "output") -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_parent = "".join(char if char.isalnum() or char in ("-", "_") else "_" for char in parent_list_id)
    return Path(output_dir) / f"KOSIS_meta_{safe_parent}_{timestamp}.xlsx"


def _tables_rows(tables: list[StatisticsTable]) -> list[list[Any]]:
    rows: list[list[Any]] = [
        ["org_id", "tbl_id", "stat_id", "table_name", "list_id", "list_name", "list_path", "raw_json"]
    ]
    for table in tables:
        rows.append(
            [
                table.org_id,
                table.tbl_id,
                table.stat_id,
                table.table_name,
                table.list_id,
                table.list_name,
                table.list_path,
                _json_text(table.raw),
            ]
        )
    return rows


def _meta_summary_rows(
    tables: list[StatisticsTable],
    meta_records: list[TableMetaRecord],
) -> list[list[Any]]:
    rows: list[list[Any]] = [
        [
            "org_id",
            "tbl_id",
            "stat_id",
            "table_name",
            "table_name_eng",
            "org_name",
            "period",
            "unit",
            "source",
            "updated_at",
            "tbl_meta_row_count",
            "tbl_meta_raw_json",
        ]
    ]
    meta_by_table: dict[tuple[str, str], dict[str, Any]] = {}
    for record in meta_records:
        meta_by_table.setdefault((record.org_id, record.tbl_id), {})[record.meta_type] = record.data

    for table in tables:
        meta = meta_by_table.get((table.org_id, table.tbl_id), {})
        rows.append(
            [
                table.org_id,
                table.tbl_id,
                table.stat_id,
                _first_value(meta.get("TBL"), "TBL_NM") or table.table_name,
                _first_value(meta.get("TBL"), "TBL_NM_ENG"),
                _first_value(meta.get("ORG"), "ORG_NM"),
                _period_text(meta.get("PRD")),
                _joined_unique(meta.get("UNIT"), "UNIT_NM"),
                _first_value(meta.get("SOURCE"), "SOURCE_NM", "SOURCE"),
                _first_value(meta.get("NCD"), "NCD", "SEND_DE", "UPDT_DE"),
                len(list(_iter_dicts(meta.get("TBL")))),
                _json_text(meta.get("TBL")),
            ]
        )
    return rows


def _raw_meta_rows(meta_records: list[TableMetaRecord]) -> list[list[Any]]:
    rows: list[list[Any]] = [["org_id", "tbl_id", "stat_id", "table_name", "meta_type", "raw_json"]]
    for record in meta_records:
        rows.append(
            [
                record.org_id,
                record.tbl_id,
                record.stat_id,
                record.table_name,
                record.meta_type,
                _json_text(record.data),
            ]
        )
    return rows


def _meta_type_rows(meta_records: list[TableMetaRecord], meta_type: str) -> list[list[Any]]:
    rows: list[list[Any]] = [
        ["org_id", "tbl_id", "stat_id", "table_name", "meta_type", "row_index", "raw_json"]
    ]
    if meta_type not in TABLE_META_TYPES:
        return rows

    for record in meta_records:
        if record.meta_type != meta_type:
            continue
        items = list(_iter_dicts(record.data))
        if not items:
            rows.append(
                [
                    record.org_id,
                    record.tbl_id,
                    record.stat_id,
                    record.table_name,
                    record.meta_type,
                    1,
                    _json_text(record.data),
                ]
            )
            continue

        for index, item in enumerate(items, start=1):
            rows.append(
                [
                    record.org_id,
                    record.tbl_id,
                    record.stat_id,
                    record.table_name,
                    record.meta_type,
                    index,
                    _json_text(item),
                ]
            )
    return rows


def _item_analysis_rows(groups: list[dict[str, Any]]) -> list[list[Any]]:
    rows: list[list[Any]] = [_item_analysis_header()]
    for group in groups:
        rows.append(_item_analysis_row(group))
    return rows


def _classification_analysis_rows(groups: list[dict[str, Any]]) -> list[list[Any]]:
    rows: list[list[Any]] = [_classification_analysis_header()]
    for group in groups:
        rows.append(_classification_analysis_row(group))
    return rows


def _similar_classification_rows(groups: list[dict[str, Any]]) -> list[list[Any]]:
    rows: list[list[Any]] = [
        [
            "분류명",
            "불일치 분류값 명",
            "관련 통계표(ID)",
            "관련 통계표",
        ]
    ]
    for group in groups:
        table_refs = _classification_table_refs(group["tables"])
        rows.append(
            [
                group["obj_name"],
                " / ".join(group["item_names"]),
                ", ".join(table_ref["tbl_id"] for table_ref in table_refs),
                ", ".join(table_ref["tbl_nm"] for table_ref in table_refs),
            ]
        )
    return rows


def _comments_rows(meta_records: list[TableMetaRecord]) -> list[list[Any]]:
    rows: list[list[Any]] = [
        [
            "org_id",
            "tbl_id",
            "stat_id",
            "table_name",
            "obj_id",
            "obj_name",
            "item_id",
            "item_name",
            "comment_name",
            "comment_text",
            "raw_json",
        ]
    ]
    for record in meta_records:
        if record.meta_type != "CMMT":
            continue
        for item in _iter_dicts(record.data):
            rows.append(
                [
                    record.org_id,
                    record.tbl_id,
                    record.stat_id,
                    record.table_name,
                    item.get("OBJ_ID"),
                    item.get("OBJ_NM"),
                    item.get("ITM_ID"),
                    item.get("ITM_NM"),
                    item.get("CMMT_NM"),
                    item.get("CMMT_DC"),
                    _json_text(item),
                ]
            )
    return rows


def _analyze_item_records(meta_records: list[TableMetaRecord]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}

    for record in meta_records:
        if record.meta_type != "ITM":
            continue
        for item in _iter_dicts(record.data):
            if _text(item.get("OBJ_NM")) != "항목":
                continue
            item_name = _text(item.get("ITM_NM"))
            if not item_name:
                continue
            groups.setdefault(item_name, []).append(
                {
                    "org_id": record.org_id,
                    "tbl_id": record.tbl_id,
                    "stat_id": record.stat_id,
                    "table_name": record.table_name,
                    "obj_id": _text(item.get("OBJ_ID")),
                    "obj_name": _text(item.get("OBJ_NM")),
                    "item_id": _text(item.get("ITM_ID")),
                    "item_name": item_name,
                    "item_name_eng": _text(item.get("ITM_NM_ENG")),
                    "unit_id": _text(item.get("UNIT_ID")),
                    "unit_name": _text(item.get("UNIT_NM")),
                    "raw": item,
                }
            )

    common: list[dict[str, Any]] = []
    similar: list[dict[str, Any]] = []
    unique: list[dict[str, Any]] = []

    for item_name, entries in sorted(groups.items()):
        table_keys = {(entry["org_id"], entry["tbl_id"]) for entry in entries}
        variants: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        for entry in entries:
            key = (
                entry["item_name"],
                _casefold_text(entry["item_name_eng"]),
                entry["unit_name"],
            )
            variants.setdefault(key, []).append(entry)

        if len(table_keys) == 1:
            unique.extend(_summarize_item_variant(variant_entries) for variant_entries in variants.values())
            continue

        if len(variants) > 1:
            similar.extend(_summarize_item_variant(variant_entries) for variant_entries in variants.values())
            continue

        common.extend(_summarize_item_variant(variant_entries) for variant_entries in variants.values())

    return {
        "common": sorted(common, key=_item_sort_key),
        "similar": sorted(similar, key=_item_sort_key),
        "unique": sorted(unique, key=_item_sort_key),
    }


def _analyze_classification_records(meta_records: list[TableMetaRecord]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}

    for record in meta_records:
        if record.meta_type != "ITM":
            continue
        for item in _iter_dicts(record.data):
            obj_name = _text(item.get("OBJ_NM"))
            if not obj_name or obj_name == "항목":
                continue
            groups.setdefault(obj_name, []).append(
                {
                    "org_id": record.org_id,
                    "tbl_id": record.tbl_id,
                    "stat_id": record.stat_id,
                    "table_name": record.table_name,
                    "obj_id": _text(item.get("OBJ_ID")),
                    "obj_name": obj_name,
                    "item_id": _text(item.get("ITM_ID")),
                    "item_name": _text(item.get("ITM_NM")),
                    "item_name_eng": _text(item.get("ITM_NM_ENG")),
                    "up_item_id": _text(item.get("UP_ITM_ID")),
                    "raw": item,
                }
            )

    common: list[dict[str, Any]] = []
    similar: list[dict[str, Any]] = []
    unique: list[dict[str, Any]] = []

    for obj_name, entries in sorted(groups.items()):
        table_keys = {(entry["org_id"], entry["tbl_id"]) for entry in entries}
        summary = _summarize_classification_group(obj_name, entries)
        if len(table_keys) == 1:
            unique.append(summary)
            continue

        common.append(summary)

        if _has_different_classification_item_sets(entries):
            similar.append(summary)

    return {
        "common": sorted(common, key=_classification_sort_key),
        "similar": sorted(similar, key=_classification_sort_key),
        "unique": sorted(unique, key=_classification_sort_key),
    }


def _summarize_item_variant(entries: list[dict[str, Any]]) -> dict[str, Any]:
    table_keys = {(entry["org_id"], entry["tbl_id"]) for entry in entries}
    first = entries[0]
    return {
        "item_name": first["item_name"],
        "item_name_eng": first["item_name_eng"],
        "unit_name": first["unit_name"],
        "table_count": len(table_keys),
        "occurrence_count": len(entries),
        "tables": [
            {
                "org_id": entry["org_id"],
                "tbl_id": entry["tbl_id"],
                "stat_id": entry["stat_id"],
                "table_name": entry["table_name"],
                "obj_id": entry["obj_id"],
                "item_id": entry["item_id"],
                "unit_id": entry["unit_id"],
            }
            for entry in entries
        ],
    }


def _summarize_classification_group(obj_name: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
    table_keys = {(entry["org_id"], entry["tbl_id"]) for entry in entries}
    return {
        "obj_name": obj_name,
        "item_names": sorted({_text(entry["item_name"]) for entry in entries if _text(entry["item_name"])}),
        "table_count": len(table_keys),
        "occurrence_count": len(entries),
        "tables": [
            {
                "org_id": entry["org_id"],
                "tbl_id": entry["tbl_id"],
                "stat_id": entry["stat_id"],
                "table_name": entry["table_name"],
                "obj_id": entry["obj_id"],
                "obj_name": entry["obj_name"],
                "item_id": entry["item_id"],
                "item_name": entry["item_name"],
                "item_name_eng": entry["item_name_eng"],
                "up_item_id": entry["up_item_id"],
            }
            for entry in entries
        ],
    }


def _classification_table_refs(entries: list[dict[str, Any]]) -> list[dict[str, str]]:
    refs: dict[str, str] = {}
    for entry in entries:
        tbl_id = _text(entry.get("tbl_id"))
        if not tbl_id:
            continue
        refs.setdefault(tbl_id, _text(entry.get("table_name")))
    return [
        {
            "tbl_id": tbl_id,
            "tbl_nm": tbl_nm,
        }
        for tbl_id, tbl_nm in sorted(refs.items())
    ]


def _joined_table_ids(entries: list[dict[str, Any]]) -> str:
    return " / ".join(sorted({_text(entry.get("tbl_id")) for entry in entries if _text(entry.get("tbl_id"))}))


def _has_different_classification_item_sets(entries: list[dict[str, Any]]) -> bool:
    item_names_by_table: dict[tuple[str, str], set[str]] = {}
    for entry in entries:
        table_key = (_text(entry["org_id"]), _text(entry["tbl_id"]))
        item_names_by_table.setdefault(table_key, set())
        item_name = _text(entry["item_name"])
        if item_name:
            item_names_by_table[table_key].add(item_name)

    distinct_item_sets = {
        tuple(sorted(item_names))
        for item_names in item_names_by_table.values()
    }
    return len(distinct_item_sets) > 1


def _item_analysis_header() -> list[str]:
    return [
        "item_name",
        "item_name_eng",
        "unit_name",
        "table_count",
        "occurrence_count",
        "tbl_ids",
    ]


def _classification_analysis_header() -> list[str]:
    return [
        "obj_name",
        "item_names",
        "table_count",
        "tbl_ids",
    ]


def _item_analysis_row(group: dict[str, Any]) -> list[Any]:
    return [
        group["item_name"],
        group["item_name_eng"],
        group["unit_name"],
        group["table_count"],
        group["occurrence_count"],
        _joined_table_ids(group["tables"]),
    ]


def _classification_analysis_row(group: dict[str, Any]) -> list[Any]:
    return [
        group["obj_name"],
        ", ".join(group["item_names"]),
        group["table_count"],
        _joined_table_ids(group["tables"]),
    ]


def _item_sort_key(group: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(group["item_name"]),
        str(group["item_name_eng"]),
        str(group["unit_name"]),
    )


def _classification_sort_key(group: dict[str, Any]) -> tuple[str, str]:
    return (
        str(group["obj_name"]),
        ", ".join(group["item_names"]),
    )


def _explanation_rows(explanation_records: list[StatisticsExplanationRecord]) -> list[list[Any]]:
    rows: list[list[Any]] = [["stat_id", "meta_item", "org_id", "statsNm", "raw_json"]]
    for record in explanation_records:
        rows.append(
            [
                record.stat_id,
                record.meta_item,
                record.org_id,
                _first_value(record.data, "statsNm"),
                _json_text(record.data),
            ]
        )
    return rows


def _error_rows(
    errors: list[CollectionError | MetaCollectionError | ExplanationCollectionError],
) -> list[list[Any]]:
    rows: list[list[Any]] = [["error_type", "org_id", "tbl_id", "stat_id", "meta_type", "message", "raw_json"]]
    for error in errors:
        error_dict = error.to_dict()
        rows.append(
            [
                type(error).__name__,
                error_dict.get("org_id"),
                error_dict.get("tbl_id"),
                error_dict.get("stat_id"),
                error_dict.get("meta_type") or error_dict.get("meta_item"),
                error_dict.get("message"),
                _json_text(error_dict),
            ]
        )
    return rows


def _write_xlsx(path: Path, sheets: list[tuple[str, list[list[Any]]]]) -> None:
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _content_types_xml(len(sheets)))
        archive.writestr("_rels/.rels", _root_rels_xml())
        archive.writestr("xl/workbook.xml", _workbook_xml([name for name, _rows in sheets]))
        archive.writestr("xl/_rels/workbook.xml.rels", _workbook_rels_xml(len(sheets)))
        archive.writestr("xl/styles.xml", _styles_xml())
        for index, (_name, rows) in enumerate(sheets, start=1):
            archive.writestr(f"xl/worksheets/sheet{index}.xml", _worksheet_xml(rows))


def _worksheet_xml(rows: list[list[Any]]) -> str:
    row_xml = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for column_index, value in enumerate(row, start=1):
            ref = f"{_column_name(column_index)}{row_index}"
            text = _cell_text(value)
            style = ' s="1"' if row_index == 1 else ""
            cells.append(f'<c r="{ref}" t="inlineStr"{style}><is><t>{escape(_xml_text(text))}</t></is></c>')
        row_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetViews><sheetView workbookViewId=\"0\"><pane ySplit=\"1\" topLeftCell=\"A2\" "
        'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
        f"<sheetData>{''.join(row_xml)}</sheetData>"
        "</worksheet>"
    )


def _content_types_xml(sheet_count: int) -> str:
    overrides = [
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    for index in range(1, sheet_count + 1):
        overrides.append(
            f'<Override PartName="/xl/worksheets/sheet{index}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f"{''.join(overrides)}"
        "</Types>"
    )


def _root_rels_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )


def _workbook_xml(sheet_names: list[str]) -> str:
    sheets = []
    for index, name in enumerate(sheet_names, start=1):
        sheets.append(
            f'<sheet name="{escape(name)}" sheetId="{index}" '
            f'r:id="rId{index}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f"<sheets>{''.join(sheets)}</sheets>"
        "</workbook>"
    )


def _workbook_rels_xml(sheet_count: int) -> str:
    relationships = []
    for index in range(1, sheet_count + 1):
        relationships.append(
            f'<Relationship Id="rId{index}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{index}.xml"/>'
        )
    relationships.append(
        f'<Relationship Id="rId{sheet_count + 1}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{''.join(relationships)}"
        "</Relationships>"
    )


def _styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0"/></cellXfs>'
        "</styleSheet>"
    )


def _column_name(index: int) -> str:
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    if len(text) > EXCEL_CELL_LIMIT:
        return text[: EXCEL_CELL_LIMIT - 15] + "...[truncated]"
    return text


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _casefold_text(value: Any) -> str:
    return _text(value).casefold()


def _xml_text(text: str) -> str:
    return "".join(
        char
        for char in text
        if char in ("\t", "\n", "\r") or ord(char) >= 32
    )


def _json_text(value: Any) -> str:
    return _cell_text(json.dumps(value, ensure_ascii=False, sort_keys=True))


def _first_value(data: Any, *keys: str) -> str | None:
    if isinstance(data, list):
        for item in data:
            value = _first_value(item, *keys)
            if value:
                return value
    if isinstance(data, dict):
        for key in keys:
            value = data.get(key)
            if value is not None and str(value).strip():
                return str(value).strip()
    return None


def _joined_unique(data: Any, key: str) -> str | None:
    values: list[str] = []
    for item in _iter_dicts(data):
        value = item.get(key)
        if value is not None:
            text = str(value).strip()
            if text and text not in values:
                values.append(text)
    return ", ".join(values) if values else None


def _period_text(data: Any) -> str | None:
    values: list[str] = []
    for item in _iter_dicts(data):
        period = item.get("PRD_SE")
        start = item.get("STRT_PRD_DE")
        end = item.get("END_PRD_DE")
        if period or start or end:
            values.append(f"{period or ''}: {start or ''}~{end or ''}".strip())
    return "; ".join(values) if values else None


def _iter_dicts(data: Any) -> Iterable[dict[str, Any]]:
    if isinstance(data, dict):
        yield data
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                yield item
