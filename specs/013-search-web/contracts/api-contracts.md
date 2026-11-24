# API Contracts：一鍵搜尋並匯入（連續分頁 + 多關鍵字）

## 1. 端點

- `POST /api/health-education/contents/import-from-mcp`

> 說明：沿用既有端點，擴充 request/response 結構。

---

## 2. Request（新版）

```json
{
  "source_name": "mcp-firecrawl-search",
  "keywords": ["透析", "飲食"],
  "operator": "AND",
  "sort": "relevance",
  "time_range": "30d",
  "limit": 10,
  "resume_mode": "continue",
  "query_state_id": "",
  "auto_import": true
}
```

### 欄位定義

- `keywords`: `string[]`，至少 1 個，最多 8 個。
- `operator`: `AND | OR`，預設 `AND`。
- `sort`: `relevance | date`，預設 `relevance`。
- `time_range`: `24h | 7d | 30d | all`，預設 `30d`。
- `limit`: `1~10`，預設 `5`。
- `resume_mode`: `continue | reset`，預設 `continue`。
- `query_state_id`: 可選，指定沿用某個查詢狀態。
- `auto_import`: `true|false`，預設 `true`。

---

## 3. Request（舊版相容）

```json
{
  "topic": "透析飲食與生活照護",
  "limit": 5
}
```

相容轉換規則：

- `topic` -> `keywords=[topic]`
- `operator=AND`
- `resume_mode=continue`

---

## 4. Response 200（成功且有候選）

```json
{
  "ok": true,
  "source_name": "mcp-firecrawl-search",
  "requested_limit": 10,
  "parsed_items": 10,
  "created": 6,
  "skipped_duplicate": 3,
  "skipped_blocked": 1,
  "skipped_invalid": 0,
  "items": [],
  "query": {
    "keywords": ["透析", "飲食"],
    "operator": "AND",
    "sort": "relevance",
    "time_range": "30d"
  },
  "query_state": {
    "id": "qstate-uuid",
    "fingerprint": "sha256:...",
    "resume_mode": "continue",
    "offset_start": 10,
    "offset_next": 20,
    "has_more": true,
    "cursor": "",
    "last_executed_at": "2026-10-16T10:00:00+08:00"
  },
  "mcp_search": {
    "mcp_tool_name": "firecrawl-mcp",
    "call_ok": true,
    "call_attempts": [],
    "items": []
  }
}
```

---

## 5. Response 200（成功但無可匯入）

```json
{
  "ok": true,
  "created": 0,
  "parsed_items": 0,
  "mcp_error": "MCP 搜尋已完成，但未產生可匯入候選內容（可能是搜尋結果為空或回傳格式不符）。",
  "query_state": {
    "id": "qstate-uuid",
    "offset_start": 20,
    "offset_next": 20,
    "has_more": false
  }
}
```

---

## 6. 錯誤回應

### 400（參數錯誤）

```json
{
  "detail": "operator 僅支援 AND/OR"
}
```

### 403（權限不足）

```json
{
  "detail": "無權限操作衛教內容管理"
}
```

---

## 7. 流程規格（後端）

1. 正規化查詢條件（keywords/operator/sort/time_range/limit）。
2. 產生 `fingerprint`，查找或建立 `WebSearchQueryState`。
3. 依 `resume_mode` 決定 `offset_start`：
   - `continue`: 用既有 `offset_next`
   - `reset`: 歸零
4. 組裝 MCP 查詢 payload（帶 AND/OR 語法與分頁資訊）。
5. 萃取候選內容，執行既有匯入與去重。
6. 更新 `query_state.offset_next/cursor/has_more/last_executed_at`。
7. 寫入 `WebSearchExecutionLog` 並回傳 API 結果。
