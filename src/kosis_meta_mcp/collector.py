from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .client import KosisApiError, KosisClient

TABLE_META_TYPES = ("TBL", "ORG", "PRD", "ITM", "CMMT", "UNIT", "SOURCE", "WGT", "NCD")


@dataclass(frozen=True)
class StatisticsTable:
    org_id: str
    tbl_id: str
    stat_id: str | None = None
    table_name: str | None = None
    list_id: str | None = None
    list_name: str | None = None
    list_path: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CollectionError:
    parent_list_id: str
    list_path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class TableCollectionResult:
    parent_list_id: str
    tables: list[StatisticsTable]
    errors: list[CollectionError]

    def to_dict(self) -> dict[str, Any]:
        return {
            "parent_list_id": self.parent_list_id,
            "count": len(self.tables),
            "tables": [table.to_dict() for table in self.tables],
            "errors": [error.to_dict() for error in self.errors],
        }


@dataclass(frozen=True)
class TableMetaRecord:
    org_id: str
    tbl_id: str
    meta_type: str
    data: Any
    stat_id: str | None = None
    table_name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MetaCollectionError:
    org_id: str
    tbl_id: str
    meta_type: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class TableMetaCollectionResult:
    tables_count: int
    meta_types: list[str]
    records: list[TableMetaRecord]
    errors: list[MetaCollectionError]

    def to_dict(self) -> dict[str, Any]:
        return {
            "tables_count": self.tables_count,
            "meta_types": self.meta_types,
            "records_count": len(self.records),
            "records": [record.to_dict() for record in self.records],
            "errors": [error.to_dict() for error in self.errors],
        }


@dataclass(frozen=True)
class StatisticsExplanationRecord:
    stat_id: str
    data: Any
    meta_item: str = "All"
    org_id: str | None = None
    tbl_id: str | None = None
    table_name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ExplanationCollectionError:
    stat_id: str
    meta_item: str
    message: str
    org_id: str | None = None
    tbl_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StatisticsExplanationCollectionResult:
    statistics_count: int
    meta_item: str
    records: list[StatisticsExplanationRecord]
    errors: list[ExplanationCollectionError]

    def to_dict(self) -> dict[str, Any]:
        return {
            "statistics_count": self.statistics_count,
            "meta_item": self.meta_item,
            "records_count": len(self.records),
            "records": [record.to_dict() for record in self.records],
            "errors": [error.to_dict() for error in self.errors],
        }


class StatisticsTableCollector:
    def __init__(
        self,
        client: KosisClient,
        vw_cd: str = "MT_ZTITLE",
        max_depth: int = 30,
    ) -> None:
        self.client = client
        self.vw_cd = vw_cd
        self.max_depth = max_depth

    def collect(self, parent_list_id: str) -> TableCollectionResult:
        tables: dict[tuple[str, str], StatisticsTable] = {}
        errors: list[CollectionError] = []
        visited: set[str] = set()

        self._walk(
            parent_list_id=parent_list_id,
            path=[parent_list_id],
            depth=0,
            tables=tables,
            errors=errors,
            visited=visited,
        )

        sorted_tables = sorted(
            tables.values(),
            key=lambda table: (
                table.list_path or "",
                table.org_id,
                table.tbl_id,
            ),
        )
        return TableCollectionResult(
            parent_list_id=parent_list_id,
            tables=sorted_tables,
            errors=errors,
        )

    def _walk(
        self,
        parent_list_id: str,
        path: list[str],
        depth: int,
        tables: dict[tuple[str, str], StatisticsTable],
        errors: list[CollectionError],
        visited: set[str],
    ) -> None:
        if parent_list_id in visited:
            return
        if depth > self.max_depth:
            errors.append(
                CollectionError(
                    parent_list_id=parent_list_id,
                    list_path=" > ".join(path),
                    message=f"Maximum traversal depth exceeded: {self.max_depth}",
                )
            )
            return

        visited.add(parent_list_id)
        try:
            items = self.client.get_statistics_list(parent_list_id, self.vw_cd)
        except KosisApiError as exc:
            errors.append(
                CollectionError(
                    parent_list_id=parent_list_id,
                    list_path=" > ".join(path),
                    message=str(exc),
                )
            )
            return

        for item in items:
            org_id = _first_text(item, "ORG_ID", "orgId", "ORGID", "org_id")
            tbl_id = _first_text(item, "TBL_ID", "tblId", "TBLID", "tbl_id")
            stat_id = _first_text(item, "STAT_ID", "statId", "STATID", "stat_id")
            table_name = _first_text(item, "TBL_NM", "tblNm", "TBLNM", "tbl_name")
            list_id = _first_text(item, "LIST_ID", "listId", "LISTID", "list_id")
            list_name = _first_text(item, "LIST_NM", "listNm", "LISTNM", "list_name")

            child_path = [*path, _display_node(list_id, list_name)] if list_id or list_name else path

            if org_id and tbl_id:
                key = (org_id, tbl_id)
                tables.setdefault(
                    key,
                    StatisticsTable(
                        org_id=org_id,
                        tbl_id=tbl_id,
                        stat_id=stat_id,
                        table_name=table_name or list_name,
                        list_id=list_id,
                        list_name=list_name,
                        list_path=" > ".join(child_path),
                        raw=item,
                    ),
                )
                continue

            if list_id:
                self._walk(
                    parent_list_id=list_id,
                    path=child_path,
                    depth=depth + 1,
                    tables=tables,
                    errors=errors,
                    visited=visited,
                )


class TableMetaCollector:
    def __init__(
        self,
        client: KosisClient,
        meta_types: list[str] | tuple[str, ...] | None = None,
    ) -> None:
        self.client = client
        self.meta_types = _normalize_meta_types(meta_types)

    def collect_table(
        self,
        org_id: str,
        tbl_id: str,
        stat_id: str | None = None,
        table_name: str | None = None,
    ) -> TableMetaCollectionResult:
        table = StatisticsTable(
            org_id=org_id,
            tbl_id=tbl_id,
            stat_id=stat_id,
            table_name=table_name,
        )
        return self.collect_tables([table])

    def collect_tables(self, tables: list[StatisticsTable]) -> TableMetaCollectionResult:
        records: list[TableMetaRecord] = []
        errors: list[MetaCollectionError] = []

        for table in tables:
            for meta_type in self.meta_types:
                try:
                    data = self.client.get_table_meta(
                        org_id=table.org_id,
                        tbl_id=table.tbl_id,
                        meta_type=meta_type,
                    )
                except KosisApiError as exc:
                    errors.append(
                        MetaCollectionError(
                            org_id=table.org_id,
                            tbl_id=table.tbl_id,
                            meta_type=meta_type,
                            message=str(exc),
                        )
                    )
                    continue

                records.append(
                    TableMetaRecord(
                        org_id=table.org_id,
                        tbl_id=table.tbl_id,
                        stat_id=table.stat_id,
                        table_name=table.table_name,
                        meta_type=meta_type,
                        data=data,
                    )
                )

        return TableMetaCollectionResult(
            tables_count=len(tables),
            meta_types=list(self.meta_types),
            records=records,
            errors=errors,
        )


class StatisticsExplanationCollector:
    def __init__(
        self,
        client: KosisClient,
        meta_item: str = "All",
    ) -> None:
        self.client = client
        self.meta_item = meta_item

    def collect_statistic(
        self,
        stat_id: str,
        org_id: str | None = None,
        tbl_id: str | None = None,
        table_name: str | None = None,
    ) -> StatisticsExplanationCollectionResult:
        table = StatisticsTable(
            org_id=org_id or "",
            tbl_id=tbl_id or "",
            stat_id=stat_id,
            table_name=table_name,
        )
        return self.collect_tables([table])

    def collect_tables(self, tables: list[StatisticsTable]) -> StatisticsExplanationCollectionResult:
        records: list[StatisticsExplanationRecord] = []
        errors: list[ExplanationCollectionError] = []
        selected_tables: list[StatisticsTable] = []

        for table in tables:
            if not table.stat_id:
                continue
            selected_tables.append(table)
            break

        for table in selected_tables:
            try:
                data = self.client.get_statistics_explanation(
                    stat_id=table.stat_id or "",
                    meta_item=self.meta_item,
                )
            except KosisApiError as exc:
                errors.append(
                    ExplanationCollectionError(
                        stat_id=table.stat_id,
                        meta_item=self.meta_item,
                        org_id=table.org_id or None,
                        tbl_id=table.tbl_id or None,
                        message=str(exc),
                    )
                )
                continue

            records.append(
                StatisticsExplanationRecord(
                    stat_id=table.stat_id,
                    meta_item=self.meta_item,
                    org_id=table.org_id or None,
                    tbl_id=table.tbl_id or None,
                    table_name=table.table_name,
                    data=data,
                )
            )

        return StatisticsExplanationCollectionResult(
            statistics_count=len(selected_tables),
            meta_item=self.meta_item,
            records=records,
            errors=errors,
        )


def _first_text(item: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = item.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None


def _display_node(list_id: str | None, list_name: str | None) -> str:
    if list_id and list_name:
        return f"{list_id}({list_name})"
    return list_id or list_name or "unknown"


def _normalize_meta_types(meta_types: list[str] | tuple[str, ...] | None) -> tuple[str, ...]:
    if meta_types is None:
        return TABLE_META_TYPES

    normalized = tuple(meta_type.strip().upper() for meta_type in meta_types if meta_type.strip())
    invalid = sorted(set(normalized) - set(TABLE_META_TYPES))
    if invalid:
        raise ValueError(f"Unsupported KOSIS table meta type(s): {', '.join(invalid)}")
    return normalized
