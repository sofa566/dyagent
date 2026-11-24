# Implementation Plan: 腎友照護 GraphRAG（Neo4j）+ Guardrails

**Branch**: `012-renal-neo4j` | **Date**: 2026-10-12 | **Spec**: `specs/012-renal-neo4j/spec.md`
**Input**: Feature specification from `/specs/012-renal-neo4j/spec.md`

## Summary

本變更把腎友問答主幹改為 GraphRAG：

1. 問題先做 text-to-cypher，再查 Neo4j。
2. 回答整合病患個人病史與近期狀態。
3. 以 Guardrails 規則引擎控管醫療風險與輸出。
4. approved 衛教內容先經 LLM 結構化抽取，再轉安全 Cypher 入圖譜。

## Technical Context

**Language/Version**: Python 3.11、JavaScript ES2022
**Primary Dependencies**: FastAPI、SQLAlchemy、Neo4j Driver、LiteLLM/OpenAI SDK
**Storage**: PostgreSQL（業務資料）、Neo4j（知識圖譜）、Redis（現有排程）
**Testing**: PyTest（整合/服務測試）
**Target Platform**: Linux + Docker
**Project Type**: Backend + Frontend（LINE/Chat 問答路徑）

## Constitution Check

- Code Quality：查詢轉譯、圖譜查詢、規則引擎、回答組裝分層。
- Testing Standards：覆蓋紅旗情境、Cypher 安全、approved 入庫。
- UX Consistency：維持既有 LINE 與 chat 入口，不改操作習慣。
- Documentation：規格與運維說明使用繁中。

GATE 結論：通過。

## Planned Source Structure

```text
backend/
├── src/
│   ├── services/
│   │   ├── graphrag/
│   │   │   ├── neo4j_client.py
│   │   │   ├── text_to_cypher_service.py
│   │   │   ├── patient_context_service.py
│   │   │   ├── guardrails_service.py
│   │   │   └── renal_graphrag_service.py
│   │   └── health_education_service.py（approved 後觸發 ingest）
│   ├── api/routes/
│   │   ├── line_integration.py（改走 GraphRAG pipeline）
│   │   └── chat.py（腎友代理路徑接 GraphRAG）
│   └── core/config.py（Neo4j 與 Guardrails 設定）
└── tests/
    └── integration/
        ├── test_renal_graphrag_api.py
        └── test_graph_ingest_from_approved_content.py

neo4j/
├── init_db.cypher（既有）
└── main.py（作為轉譯規則參考，不直接當線上路由）
```

## Phase Plan

### Phase 1：GraphRAG 核心服務化

1. 將 `neo4j/main.py` 的流程拆成 backend 可重用 service。
2. 實作 Cypher 安全白名單（唯讀）與超時控制。
3. 建立 Graph 查詢稽核結構（query、hits、錯誤碼）。

### Phase 2：病患上下文 + Guardrails

1. 建立病患上下文組裝（病史、監測、透析、追蹤）。
2. 建立 Guardrails 規則引擎（紅旗、禁忌、證據不足降級）。
3. 完成 Graph 證據 + Patient Context 回答組裝。

### Phase 3：入口整合（LINE + Chat）

1. `line_integration.py` 的 `_run_agent_reply` 接入 GraphRAG pipeline。
2. `chat.py` 對腎友代理路徑接入 GraphRAG。
3. 保留非腎友場景 fallback（既有流程）。

### Phase 4：approved 內容圖譜入庫

1. 在 `approve_content` 後觸發 ingest job。
2. LLM 依 schema 產生結構化資料（非直接執行自由 Cypher）。
3. 後端驗證後轉 `MERGE` Cypher 寫入 Neo4j；失敗進人工覆核。

### Phase 5：測試與驗收

1. 紅旗問題安全回覆測試。
2. 惡意 Cypher/寫入 Cypher 阻擋測試。
3. approved 內容入圖譜成功/失敗分流測試。
4. LINE/Chat 整合路徑回歸測試。

## Risks & Mitigations

1. **LLM 轉譯不穩定**：加入 schema 驗證與 query guard，必要時回退保守模板。
2. **圖譜汙染風險**：approved 入庫前先抽取驗證，失敗不寫入正式圖譜。
3. **查詢延遲**：限制 top-k、Cypher 複雜度與 timeout，超時即降級。
