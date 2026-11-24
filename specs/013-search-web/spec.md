# 功能規格：一鍵搜尋並匯入（連續分頁 + 多關鍵字）

**Feature Branch**: `013-search-web`
**Created**: 2026-10-16
**Status**: Draft
**Input**: User description: "一鍵搜尋並匯入要記住上次搜尋進度，且支援多字串 AND/OR，避免每次都拿到同一批。"

## 使用者情境與測試（必要）

### 使用者故事 1 - 同查詢可續抓下一批（Priority: P1）

作為營運人員，我希望同一組搜尋條件再次搜尋時，系統自動從下一批開始，而不是永遠拿前 10 筆。

**Why this priority**: 這是目前最痛點，直接影響匯入效率。

**Independent Test**: 連續兩次以相同查詢執行搜尋，第二次結果 `offset_start` 應大於第一次。

**Acceptance Scenarios**:

1. **Given** 第一次以同條件查詢取得 10 筆，**When** 再次按搜尋，**Then** 系統應回傳下一批（例如 11~20）。
2. **Given** 使用者按「重新開始」，**When** 執行搜尋，**Then** 需從第 1 批重新抓取。

---

### 使用者故事 2 - 多關鍵字 AND/OR 查詢（Priority: P1）

作為營運人員，我希望可用多關鍵字搜尋，並可指定 `AND`（同時包含）或 `OR`（任一包含）。

**Why this priority**: 實務上常需「A 且 B」來縮小結果，或「A 或 B」擴大候選池。

**Independent Test**: 使用同一組 keywords，切換 `operator=AND/OR`，結果集合應有可觀察差異。

**Acceptance Scenarios**:

1. **Given** keywords = ["A", "B"] 且 operator=AND，**When** 搜尋，**Then** 回傳內容需符合 A 與 B 同時命中語意。
2. **Given** keywords = ["A", "B"] 且 operator=OR，**When** 搜尋，**Then** 回傳內容需符合任一命中語意。

---

### 使用者故事 3 - 匯入去重與可追溯（Priority: P1）

作為管理者，我希望不同批次或不同查詢重複命中的內容不會重複匯入，並可追查每次搜尋條件。

**Why this priority**: 防止資料污染與人工清理成本。

**Independent Test**: 兩次不同查詢返回同 URL，第二次匯入應標記 duplicate 且不新增內容。

**Acceptance Scenarios**:

1. **Given** 匯入內容 URL 已存在，**When** 匯入流程執行，**Then** 該筆應被計入 `skipped_duplicate`。
2. **Given** 搜尋呼叫成功，**When** 查詢稽核紀錄，**Then** 能看到本次查詢條件與分頁狀態。

## 邊界情境

- 同一使用者快速連點搜尋造成併發請求，需避免分頁進度被覆寫。
- 搜尋工具不回傳 cursor 時，需用 offset fallback（向前丟棄）維持可用。
- 查詢條件略有差異（例如 sort/time_range）時，需視為新查詢狀態。
- 查詢狀態過期（TTL）後，需重置為第一批。

## 需求（必要）

### 功能需求

- **FR-001**: 系統 MUST 以「查詢條件指紋」儲存搜尋進度，不得僅用單一字串。
- **FR-002**: 系統 MUST 支援 `resume_mode=continue|reset` 控制是否沿用上次分頁。
- **FR-003**: 系統 MUST 支援多關鍵字輸入（`keywords[]`）與 `operator=AND|OR`。
- **FR-004**: 系統 MUST 在回應中回傳 `query_state_id`、`offset_start`、`offset_next`、`has_more`。
- **FR-005**: 系統 MUST 對匯入內容執行去重（至少以 `source_url` 為唯一鍵）。
- **FR-006**: 系統 MUST 紀錄每次搜尋請求與結果摘要（成功/失敗、筆數、耗時、條件）。
- **FR-007**: 系統 MUST 向下相容現有 `topic + limit` 呼叫方式。
- **FR-008**: 若搜尋工具支援原生 cursor，系統 MUST 優先使用 cursor；否則使用 offset fallback。

### 非功能需求

- **NFR-001**: 相同查詢條件在連續請求下，分頁結果順序需可預測且可重現。
- **NFR-002**: 查詢狀態寫入需具備基本併發保護（樂觀鎖或版本欄位）。
- **NFR-003**: 每次搜尋 API 平均回應時間不應因 offset fallback 無限制上升，需有最大掃描上限。

### 關鍵實體

- **WebSearchQueryState**：儲存查詢條件指紋、分頁進度、TTL、最後成功時間。
- **WebSearchExecutionLog**：儲存每次搜尋呼叫參數、結果摘要、錯誤碼。
- **HealthEducationContent**：既有匯入目標內容實體（重複判斷以 `source_url` 為主）。

## 成功指標（必要）

### 可量測成果

- **SC-001**: 同條件連續 3 次搜尋，至少 95% 情況不重複回傳同一首批集合。
- **SC-002**: `AND/OR` 模式切換後，結果集合差異可被觀測（非完全相同）比例 >= 90%。
- **SC-003**: 匯入去重命中正確率 100%（URL 已存在不可重複建立）。
- **SC-004**: 查詢稽核覆蓋率 100%（每次搜尋均有 execution log）。
