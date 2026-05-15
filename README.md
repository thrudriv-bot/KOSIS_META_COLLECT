# KOSIS Meta MCP

KOSIS 통계목록코드(`parentListId`)를 입력받아 하위 목록을 재귀 탐색하고, 목록에 속한 모든 통계표의 `ORG_ID`, `TBL_ID` 정보를 수집하는 MCP 서버입니다.

## 현재 구현 범위

- `statisticsList.do?method=getList` 호출
- 하위 통계목록 재귀 탐색
- 통계표 항목의 `org_id`, `tbl_id`, `stat_id`, `table_name`, `list_path` 수집
- `org_id + tbl_id` 기준 중복 제거
- 통계표별 메타 조회: `TBL`, `ORG`, `PRD`, `ITM`, `CMMT`, `UNIT`, `SOURCE`, `WGT`, `NCD`
- 통계설명 조회: `statisticsExplData.do?method=getList`
- 조회 결과 엑셀 파일 생성
- MCP tool 및 CLI 제공

## MCP Tool

### `kosis_collect_tables`

입력:

```json
{
  "parent_list_id": "D_2",
  "api_key": "KOSIS_API_KEY",
  "vw_cd": "MT_ZTITLE"
}
```

### `kosis_collect_table_meta`

단일 통계표의 메타를 조회합니다.

입력:

```json
{
  "org_id": "101",
  "tbl_id": "DT_1DA7001",
  "api_key": "KOSIS_API_KEY",
  "meta_types": ["TBL", "ORG", "PRD", "ITM", "CMMT", "UNIT", "SOURCE", "WGT", "NCD"]
}
```

### `kosis_collect_tables_meta`

`kosis_collect_tables` 결과의 `tables` 배열을 받아 여러 통계표의 메타를 조회합니다.

대량 호출이 될 수 있으므로 테스트할 때는 `max_tables`를 지정하는 것을 권장합니다.

### `kosis_collect_statistics_explanation`

단일 `statId`의 통계설명을 조회합니다.

입력:

```json
{
  "stat_id": "1962002",
  "api_key": "KOSIS_API_KEY",
  "meta_item": "All"
}
```

### `kosis_collect_tables_explanations`

`kosis_collect_tables` 결과의 `tables` 배열에서 `stat_id`를 중복 제거한 뒤 통계설명을 조회합니다.

### `kosis_collect_meta_excel`

목록 탐색, 통계표별 메타 조회, 통계설명 조회를 실행한 뒤 엑셀 파일로 저장합니다.

입력:

```json
{
  "parent_list_id": "D_2",
  "api_key": "KOSIS_API_KEY",
  "output_dir": "output",
  "max_tables": 10,
  "max_statistics": 3
}
```

대량 호출 테스트 전에는 `max_tables`, `max_statistics`를 지정하는 것을 권장합니다.

`api_key`를 생략하면 환경변수 `KOSIS_API_KEY`를 사용합니다.

출력:

```json
{
  "parent_list_id": "D_2",
  "count": 123,
  "tables": [
    {
      "org_id": "101",
      "tbl_id": "DT_1DA7001",
      "stat_id": "1962009",
      "table_name": "...",
      "list_path": "D_2 > B11 > ..."
    }
  ],
  "errors": []
}
```

## CLI 테스트

```powershell
$env:KOSIS_API_KEY="..."
python -m kosis_meta_mcp.cli D_2
```

요약만 확인하려면:

```powershell
python run_collect_tables.py D_2 --summary
```

단일 통계표 메타를 확인하려면:

```powershell
python run_collect_table_meta.py 101 DT_1DA7001 --summary
```

단일 통계설명을 확인하려면:

```powershell
python run_collect_statistics_explanation.py 1962002 --summary
```

`statId=1962002`는 기본값이라 생략할 수 있습니다.

```powershell
python run_collect_statistics_explanation.py --summary
```

엑셀 파일을 생성하려면:

```powershell
python run_collect_meta_excel.py D_2 --max-tables 3 --max-statistics 1
```

생성되는 시트:

```text
01_공통항목
02_유사항목
03_유일항목
04_공통분류
05_유사분류
06_유일분류
07_통계표경로
08_통계표기본정보
09_작성기관
10_수록주기
11_분류항목
12_단위
13_문의처
14_가중치
15_갱신일
16_주석
17_통계설명
18_errors
```
