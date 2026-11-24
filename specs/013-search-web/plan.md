# Implementation Plan: 一鍵搜尋並匯入（連續分頁 + 多關鍵字）

**Branch**: `013-search-web` | **Date**: 2026-10-16 | **Spec**: `specs/013-search-web/spec.md`
**Input**: Feature specification from `/specs/013-search-web/spec.md`

## Summary

本變更聚焦在衛教「一鍵搜尋並匯入」流程：

1. 以查詢條件指紋保存搜尋進度，避免重複拿到前 5/10 筆。
2. 增加多關鍵字 + `AND/OR` 查詢語意。
3. 擴充回應內容，提供可追蹤分頁資訊與查詢狀態。
4. 保留現有 API 相容能力，漸進升級前端。

## Technical Context

**Language/Version**: Python 3.11（後端）
**Primary Dependencies**: FastAPI、SQLAlchemy、既有 ChatRouter/MCPClient
**Storage**: PostgreSQL（查詢狀態與執行紀錄）
**Testing**: PyTest（integration + service）
**Target Platform**: Linux
**Project Type**: Backend API

## Constitution Check

- Code Quality：查詢組裝、狀態管理、匯入流程分層。
- Testing Standards：覆蓋 continue/reset、AND/OR、去重、併發。
- UX Consistency：沿用既有 endpoint 並擴充欄位。
- Documentation：規格、契約、任務均為繁中。

GATE 結論：通過。

## Planned Source Structure

```text
specs/013-search-web/
├── change.md
├── spec.md
├── plan.md
├── tasks.md
└── contracts/
    └── api-contracts.md

backend/
├── src/models/
│   └── __init__.py（新增 WebSearchQueryState / WebSearchExecutionLog）
├── src/services/
│   └── health_education_service.py（擴充 import-from-mcp 流程）
├── src/api/routes/
│   └── health_education.py（擴充 request schema）
└── tests/integration/
    └── test_health_education_api.py（新增分頁與 AND/OR 測試）
```

## Phase Plan

### Phase 1：資料模型與遷移

1. 新增 `WebSearchQueryState`：查詢條件、指紋、offset/cursor、TTL、版本號。
2. 新增 `WebSearchExecutionLog`：每次搜尋的輸入/輸出摘要與錯誤。
3. 建立 migration 與必要索引（`fingerprint + user_id` 唯一）。

### Phase 2：查詢條件正規化與指紋

1. 實作 `keywords + operator + sort + time_range + includeDomains + limit` 正規化。
2. 產生穩定指紋（建議 sha256）。
3. 實作 `resume_mode=continue|reset` 狀態分支。

### Phase 3：搜尋呼叫與分頁

1. 建立 MCP payload 組裝器（支援 AND/OR 語法）。
2. 優先使用 MCP 回傳 cursor；若無 cursor 用 offset fallback。
3. 更新 `offset_next/has_more` 回傳邏輯。

### Phase 4：匯入與去重整合

1. 維持既有 `_extract_candidates_from_mcp_result`。
2. 匯入前以 `source_url` 去重，回傳 `skipped_duplicate`。
3. 失敗時保留查詢紀錄並標示錯誤碼。

### Phase 5：API 與相容

1. 擴充 `POST /api/health-education/contents/import-from-mcp` request/response。
2. 保留舊參數 `topic`（轉換為 keywords 單值模式）。
3. 回傳 `query_state` 區塊給前端顯示「目前到第幾筆」。

### Phase 6：測試與驗收

1. 新增 continue/reset 測試。
2. 新增 AND/OR payload 組裝與結果差異測試。
3. 新增同 URL 跨批次去重測試。
4. 驗證舊版 topic 呼叫仍可用。
