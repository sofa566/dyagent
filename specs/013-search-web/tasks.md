# Tasks: 一鍵搜尋並匯入（連續分頁 + 多關鍵字）

**Input**: `specs/013-search-web/spec.md`, `specs/013-search-web/plan.md`

## Phase 1 - 資料模型

- [x] T001 新增 `WebSearchQueryState` 模型（fingerprint、offset/cursor、ttl、version）
- [x] T002 新增 `WebSearchExecutionLog` 模型（request/response 摘要、error_code）
- [x] T003 新增 migration 與索引（`user_id + fingerprint` 唯一）

## Phase 2 - 查詢條件與狀態

- [x] T004 實作查詢條件正規化（keywords/operator/sort/time_range/include_domains）
- [x] T005 實作查詢條件指紋（sha256）
- [x] T006 實作 `resume_mode=continue|reset` 狀態流
- [x] T007 實作狀態 TTL 過期重置

## Phase 3 - 搜尋呼叫

- [x] T008 擴充 MCP payload 組裝，支援 `AND/OR`
- [x] T009 優先支援 cursor 分頁；無 cursor 時採 offset fallback
- [x] T010 回傳 `query_state`（offset_start/offset_next/has_more/query_state_id）

## Phase 4 - 匯入整合

- [x] T011 維持現有候選萃取流程，接上新分頁狀態
- [x] T012 強化跨批次去重（`source_url`）
- [x] T013 新增查詢執行紀錄寫入（成功/失敗）

## Phase 5 - API 相容

- [x] T014 擴充 `POST /api/health-education/contents/import-from-mcp` 請求欄位
- [x] T015 保留舊版 `topic + limit` 相容邏輯
- [x] T016 更新 API 文件與範例回應

## Phase 6 - 測試與驗收

- [x] T017 整合測試：同條件連續搜尋可拿下一批
- [x] T018 整合測試：reset 可回到第一批
- [x] T019 整合測試：AND/OR 模式請求組裝正確
- [x] T020 整合測試：跨批次 duplicate 正確略過
- [x] T021 回歸測試：舊版 topic 請求仍成功
