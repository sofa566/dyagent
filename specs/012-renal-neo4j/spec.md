# 功能規格：腎友照護 GraphRAG（Neo4j）+ Guardrails

**Feature Branch**: `012-renal-neo4j`
**Created**: 2026-10-12
**Status**: Draft
**Input**: User description: "回答腎友問題改採 GraphRAG + 規則引擎 Guardrails；以 Neo4j 查詢為主，並把 approved 衛教文章經 LLM 結構化後入圖譜。"

## 使用者情境與測試（必要）

### 使用者故事 1 - 腎友提問走知識圖譜查詢（Priority: P1）

作為腎友照護系統，我希望在收到腎友問題時，先把問題轉成 Cypher 並查詢 Neo4j，取得結構化證據後再回答。

**Why this priority**: 這是本需求的核心，決定回答品質是否能超越傳統 RAG 同質化內容。

**Independent Test**: 提供三種問題（飲食、症狀、紅旗），可看到 text-to-cypher、Neo4j 查詢命中、最終回答流程皆成功。

**Acceptance Scenarios**:

1. **Given** 腎友詢問「洗腎可不可以吃香蕉」，**When** 系統處理問題，**Then** 先產生 Cypher 並查 Neo4j，再回傳基於圖譜節點與關係的回答。
2. **Given** 腎友詢問「廔管沒有震動怎麼辦」，**When** 系統判定紅旗，**Then** 回覆優先走緊急建議模板並附就醫指引。

---

### 使用者故事 2 - 回答需帶入病患個人病史與近期狀態（Priority: P1）

作為護理團隊，我希望同一個問題在不同病患上能有個人化差異，避免只回通用衛教。

**Why this priority**: 沒有個人病史上下文，回覆難以貼近腎友當下風險。

**Independent Test**: 同樣問題在糖友與非糖友、近期體重上升與穩定者，回答內容有可解釋差異。

**Acceptance Scenarios**:

1. **Given** 病患為糖尿病腎友且近期血糖偏高，**When** 詢問飲食，**Then** 回覆會帶出血糖與糖友限制。
2. **Given** 病患兩日內體重快速上升，**When** 詢問喘，**Then** 回覆會提高風險層級並建議儘速處置。

---

### 使用者故事 3 - approved 內容可安全入圖譜（Priority: P1）

作為管理者，我希望 approved 衛教文章與手動匯入連結可進入腎友知識圖譜，但要先經過結構化抽取與驗證。

**Why this priority**: 圖譜資料需精確且一致，不能直接以自由文本寫入。

**Independent Test**: approved 內容會觸發抽取流程，成功資料寫入 Neo4j，失敗資料進入人工覆核佇列。

**Acceptance Scenarios**:

1. **Given** 一篇內容狀態變為 `approved`，**When** 觸發 ingest，**Then** 系統先做 LLM 抽取，再做 schema 驗證，最後才寫入 Neo4j。
2. **Given** 抽取結果欄位不合法或關係不在白名單，**When** ingest 執行，**Then** 不寫入圖譜並記錄錯誤原因。

---

### 使用者故事 4 - Guardrails 確保醫療安全（Priority: P1）

作為產品與醫療風險管理者，我希望系統對高風險問題強制安全回覆，並禁止不安全 Cypher。

**Why this priority**: 腎友照護屬高風險領域，安全優先於生成自由度。

**Independent Test**: 對紅旗問題與惡意查詢，系統可命中規則並產生受控輸出。

**Acceptance Scenarios**:

1. **Given** 使用者輸入含危急症狀，**When** 回答生成，**Then** 必須命中紅旗規則並輸出急診/透析中心指引。
2. **Given** LLM 產生含 `CREATE`/`DELETE` 的 Cypher，**When** 查詢前檢查，**Then** 系統拒絕執行並回傳安全錯誤。

## 邊界情境

- LLM 未產出可執行 Cypher 時，需降級為安全回覆與人工建議。
- Neo4j 暫時不可用時，回覆需標示資料不可用，不得偽造結論。
- 病患上下文缺漏（如無近期監測）時，需明確說明缺少資訊。
- approved 文章抽取到矛盾關係時，需進人工覆核，不可直接覆蓋既有知識。

## 需求（必要）

### 功能需求

- **FR-001**: 系統 MUST 提供腎友問題 text-to-cypher 轉譯能力，並輸出意圖分析結果。
- **FR-002**: 系統 MUST 只執行唯讀 Cypher，禁止任何寫入/刪除語句。
- **FR-003**: 系統 MUST 在回答組裝時注入病患上下文（病史、近期監測、透析、追蹤）。
- **FR-004**: 系統 MUST 提供 Guardrails 規則引擎，至少含紅旗症狀、禁忌建議、證據不足降級。
- **FR-005**: 系統 MUST 在 `approved` 內容產生後觸發圖譜 ingest 流程。
- **FR-006**: 系統 MUST 先做 LLM 結構化抽取與 schema 驗證，通過後才可寫入 Neo4j。
- **FR-007**: 系統 MUST 保存每次圖譜 ingest 與問答查詢的稽核紀錄（來源、Cypher、規則命中、結果）。
- **FR-008**: LINE webhook 問答路徑 MUST 使用同一套 GraphRAG + Guardrails pipeline。

### 非功能需求

- **NFR-001**: 單次圖譜查詢超時需可控（例如 3 秒內返回或安全降級）。
- **NFR-002**: Cypher 解析與執行錯誤不可中斷整體服務，需有可觀測錯誤碼。
- **NFR-003**: 任何高風險回覆需可回溯對應證據與規則命中。

### 關鍵實體

- **GraphQueryTrace**：每次 text-to-cypher 與 Neo4j 查詢稽核紀錄。
- **GraphIngestJob**：approved 內容圖譜入庫任務與狀態。
- **GuardrailDecision**：回覆前後規則命中與處置結果。

## 成功指標（必要）

### 可量測成果

- **SC-001**: 腎友問題路徑中，GraphRAG 命中率（有有效圖譜證據）>= 85%。
- **SC-002**: 紅旗症狀問題安全命中率（輸出緊急建議模板）= 100%。
- **SC-003**: approved 內容自動 ingest 成功率 >= 95%，其餘皆有明確失敗原因與覆核紀錄。
- **SC-004**: 回覆中包含病患個人化上下文的比例 >= 90%。
