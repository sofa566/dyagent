# Tasks: 腎友照護 GraphRAG（Neo4j）+ Guardrails

**Input**: `specs/012-renal-neo4j/spec.md`, `specs/012-renal-neo4j/plan.md`

## Phase 1 - GraphRAG 核心服務

- [x] T001 建立 Neo4j 連線與查詢服務（讀取查詢 + timeout）
- [x] T002 建立 text-to-cypher 服務（沿用 `neo4j/main.py` 的 schema 與意圖欄位）
- [x] T003 建立 Cypher 安全檢查（只允許唯讀語句）
- [x] T004 建立圖譜查詢稽核紀錄結構（query/hits/error_code）

## Phase 2 - 病患上下文與 Guardrails

- [x] T005 建立病患上下文組裝服務（病史/監測/透析/追蹤）
- [x] T006 建立 Guardrails 規則引擎（紅旗、禁忌、證據不足）
- [x] T007 建立回答組裝器（Graph 證據 + Patient Context + 免責聲明）

## Phase 3 - 入口整合

- [x] T008 整合 `line_integration.py`：腎友問答改走 GraphRAG pipeline
- [x] T009 整合 `chat.py`：腎友代理路徑改走 GraphRAG pipeline
- [x] T010 保留非腎友場景 fallback 並加入路由判斷

## Phase 4 - approved 文章入圖譜

- [x] T011 在 `approve_content` 後觸發 Graph ingest job
- [x] T012 建立 LLM 結構化抽取（節點/關係 JSON）
- [x] T013 建立 schema 驗證與去重策略
- [x] T014 寫入安全 Cypher 轉換器（MERGE/ON CREATE SET）
- [x] T015 建立失敗轉人工覆核佇列與錯誤碼

## Phase 5 - 測試與驗收

- [x] T016 新增整合測試：紅旗問題命中 Guardrails
- [x] T017 新增整合測試：Cypher 寫入語句被阻擋
- [x] T018 新增整合測試：approved 內容入圖譜成功
- [x] T019 新增整合測試：approved 內容驗證失敗轉覆核
- [x] T020 跑驗收指令（pytest、ruff、frontend build）

### T020 拆分（執行層）

- [x] T020-1 `pytest backend/tests/integration/test_renal_graphrag_api.py`
- [x] T020-2 `pytest backend/tests/integration/test_graph_ingest_from_approved_content.py`
- [x] T020-3 `ruff check backend/src/services/graphrag backend/src/api/routes/line_integration.py backend/src/api/routes/chat.py`
- [x] T020-4 `cd frontend && npm run build`
