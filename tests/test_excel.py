from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kosis_meta_mcp.collector import StatisticsExplanationRecord, StatisticsTable, TableMetaRecord
from kosis_meta_mcp.excel import export_kosis_meta_excel


class ExcelExportTest(unittest.TestCase):
    def test_exports_xlsx_archive_with_expected_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "kosis.xlsx"

            result = export_kosis_meta_excel(
                output_path=output_path,
                tables=[
                    StatisticsTable(
                        org_id="101",
                        tbl_id="DT_1DA7001",
                        stat_id="1962009",
                        table_name="sample table",
                    )
                ],
                meta_records=[
                    TableMetaRecord(
                        org_id="101",
                        tbl_id="DT_1DA7001",
                        stat_id="1962009",
                        table_name="sample table",
                        meta_type="TBL",
                        data=[{"TBL_NM": "sample table", "TBL_NM_ENG": "sample table eng"}],
                    )
                ],
                explanation_records=[
                    StatisticsExplanationRecord(
                        stat_id="1962009",
                        org_id="101",
                        tbl_id="DT_1DA7001",
                        data=[{"statsNm": "sample statistic"}],
                    )
                ],
            )

            self.assertEqual(result.tables_count, 1)
            self.assertTrue(output_path.exists())
            with ZipFile(output_path) as archive:
                names = set(archive.namelist())
            self.assertIn("xl/workbook.xml", names)
            self.assertIn("xl/worksheets/sheet1.xml", names)
            self.assertIn("xl/worksheets/sheet18.xml", names)
            self.assertNotIn("xl/worksheets/sheet19.xml", names)
            with ZipFile(output_path) as archive:
                workbook = archive.read("xl/workbook.xml").decode("utf-8")
                summary_sheet = archive.read("xl/worksheets/sheet8.xml").decode("utf-8")
                explanation_sheet = archive.read("xl/worksheets/sheet17.xml").decode("utf-8")
            self.assertIn("08_통계표기본정보", workbook)
            self.assertNotIn("03_meta_TBL", workbook)
            self.assertIn("table_name_eng", summary_sheet)
            self.assertIn("sample table eng", summary_sheet)
            self.assertIn("tbl_meta_raw_json", summary_sheet)
            self.assertIn("statsNm", explanation_sheet)
            self.assertIn("sample statistic", explanation_sheet)
            self.assertNotIn("tbl_id", explanation_sheet)
            self.assertNotIn("table_name", explanation_sheet)

    def test_exports_item_analysis_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "kosis.xlsx"

            result = export_kosis_meta_excel(
                output_path=output_path,
                tables=[],
                meta_records=[
                    TableMetaRecord(
                        org_id="101",
                        tbl_id="T1",
                        stat_id="S1",
                        table_name="table 1",
                        meta_type="ITM",
                        data=[
                            {
                                "OBJ_NM": "항목",
                                "ITM_ID": "I1",
                                "ITM_NM": "공통",
                                "ITM_NM_ENG": "common",
                                "UNIT_NM": "명",
                            },
                            {
                                "OBJ_NM": "항목",
                                "ITM_ID": "I2",
                                "ITM_NM": "유사",
                                "ITM_NM_ENG": "Similar A",
                                "UNIT_NM": "명",
                            },
                            {
                                "OBJ_NM": "항목",
                                "ITM_ID": "I3",
                                "ITM_NM": "유일",
                                "ITM_NM_ENG": "Unique",
                                "UNIT_NM": "명",
                            },
                            {
                                "OBJ_NM": "분류",
                                "ITM_ID": "I4",
                                "ITM_NM": "제외",
                            },
                        ],
                    ),
                    TableMetaRecord(
                        org_id="101",
                        tbl_id="T2",
                        stat_id="S2",
                        table_name="table 2",
                        meta_type="ITM",
                        data=[
                            {
                                "OBJ_NM": "항목",
                                "ITM_ID": "I1",
                                "ITM_NM": "공통",
                                "ITM_NM_ENG": "Common",
                                "UNIT_NM": "명",
                            },
                            {
                                "OBJ_NM": "항목",
                                "ITM_ID": "I2",
                                "ITM_NM": "유사",
                                "ITM_NM_ENG": "Similar B",
                                "UNIT_NM": "명",
                            },
                        ],
                    ),
                ],
            )

            self.assertIn("01_공통항목", result.sheets)
            self.assertIn("02_유사항목", result.sheets)
            self.assertIn("03_유일항목", result.sheets)

            with ZipFile(output_path) as archive:
                workbook = archive.read("xl/workbook.xml").decode("utf-8")
                common_sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
                similar_sheet = archive.read("xl/worksheets/sheet2.xml").decode("utf-8")
                unique_sheet = archive.read("xl/worksheets/sheet3.xml").decode("utf-8")

            self.assertIn("01_공통항목", workbook)
            self.assertIn("02_유사항목", workbook)
            self.assertIn("03_유일항목", workbook)
            self.assertIn("tbl_ids", common_sheet)
            self.assertIn("T1 / T2", common_sheet)
            self.assertNotIn("tables_json", common_sheet)
            self.assertNotIn("raw_items_json", common_sheet)
            self.assertIn("공통", common_sheet)
            self.assertIn("유사", similar_sheet)
            self.assertIn("유일", unique_sheet)
            self.assertNotIn("Common", similar_sheet)
            self.assertNotIn("제외", common_sheet + similar_sheet + unique_sheet)

    def test_exports_classification_analysis_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "kosis.xlsx"

            result = export_kosis_meta_excel(
                output_path=output_path,
                tables=[],
                meta_records=[
                    TableMetaRecord(
                        org_id="101",
                        tbl_id="T1",
                        stat_id="S1",
                        table_name="table 1",
                        meta_type="ITM",
                        data=[
                            {
                                "OBJ_NM": "성별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C1",
                                "ITM_NM": "계",
                                "ITM_NM_ENG": "Total",
                            },
                            {
                                "OBJ_NM": "성별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C1_M",
                                "ITM_NM": "남자",
                                "ITM_NM_ENG": "Male",
                            },
                            {
                                "OBJ_NM": "성별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C1_F",
                                "ITM_NM": "여자",
                                "ITM_NM_ENG": "Female",
                            },
                            {
                                "OBJ_NM": "연령별",
                                "UP_ITM_ID": "",
                                "ITM_ID": "C2",
                                "ITM_NM": "15~19세",
                                "ITM_NM_ENG": "15 to 19 years",
                            },
                            {
                                "OBJ_NM": "지역별",
                                "UP_ITM_ID": "NULL",
                                "ITM_ID": "C3",
                                "ITM_NM": "서울",
                                "ITM_NM_ENG": "Seoul",
                            },
                            {
                                "OBJ_NM": "연령별",
                                "UP_ITM_ID": "C1",
                                "ITM_ID": "C4",
                                "ITM_NM": "20~24세",
                                "ITM_NM_ENG": "20 to 24 years",
                            },
                            {
                                "OBJ_NM": "항목",
                                "ITM_ID": "I1",
                                "ITM_NM": "제외항목",
                            },
                        ],
                    ),
                    TableMetaRecord(
                        org_id="101",
                        tbl_id="T2",
                        stat_id="S2",
                        table_name="table 2",
                        meta_type="ITM",
                        data=[
                            {
                                "OBJ_NM": "성별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C1",
                                "ITM_NM": "계",
                                "ITM_NM_ENG": "Total",
                            },
                            {
                                "OBJ_NM": "성별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C1_M",
                                "ITM_NM": "남자",
                                "ITM_NM_ENG": "Male",
                            },
                            {
                                "OBJ_NM": "성별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C1_F",
                                "ITM_NM": "여자",
                                "ITM_NM_ENG": "Female",
                            },
                            {
                                "OBJ_NM": "연령별",
                                "UP_ITM_ID": None,
                                "ITM_ID": "C2",
                                "ITM_NM": "25~29세",
                                "ITM_NM_ENG": "25 to 29 years",
                            },
                        ],
                    ),
                ],
            )

            self.assertIn("04_공통분류", result.sheets)
            self.assertIn("05_유사분류", result.sheets)
            self.assertIn("06_유일분류", result.sheets)

            with ZipFile(output_path) as archive:
                workbook = archive.read("xl/workbook.xml").decode("utf-8")
                common_sheet = archive.read("xl/worksheets/sheet4.xml").decode("utf-8")
                similar_sheet = archive.read("xl/worksheets/sheet5.xml").decode("utf-8")
                unique_sheet = archive.read("xl/worksheets/sheet6.xml").decode("utf-8")

            self.assertIn("04_공통분류", workbook)
            self.assertIn("05_유사분류", workbook)
            self.assertIn("06_유일분류", workbook)
            self.assertIn("tbl_ids", common_sheet)
            self.assertIn("T1 / T2", common_sheet)
            self.assertNotIn("tables_json", common_sheet)
            self.assertIn("tbl_ids", unique_sheet)
            self.assertIn("성별", common_sheet)
            self.assertIn("연령별", common_sheet)
            self.assertIn("연령별", similar_sheet)
            self.assertNotIn("성별", similar_sheet)
            self.assertIn("분류명", similar_sheet)
            self.assertIn("불일치 분류값 명", similar_sheet)
            self.assertIn("관련 통계표(ID)", similar_sheet)
            self.assertIn("관련 통계표", similar_sheet)
            self.assertIn("T1", similar_sheet)
            self.assertIn("T2", similar_sheet)
            self.assertIn("table 1", similar_sheet)
            self.assertIn("table 2", similar_sheet)
            self.assertIn("15~19세 / 20~24세 / 25~29세", similar_sheet)
            self.assertIn("25~29세", similar_sheet)
            self.assertIn("지역별", unique_sheet)
            self.assertNotIn("제외항목", common_sheet + similar_sheet + unique_sheet)


if __name__ == "__main__":
    unittest.main()
