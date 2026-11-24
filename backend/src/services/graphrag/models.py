from __future__ import annotations

from pydantic import BaseModel, Field


class IntentAnalysis(BaseModel):
    # 目的：標準化腎友問題的意圖解析結果。
    # 為什麼：後續 Guardrails 與回答組裝需依固定欄位判斷風險與主題。
    is_red_flag: bool = False
    dialysis_type: list[str] = Field(default_factory=list)
    detected_symptoms: list[str] = Field(default_factory=list)
    target_food_or_topic: list[str] = Field(default_factory=list)
    urgency_level: str | None = None


class TextToCypherResult(BaseModel):
    # 目的：封裝 text-to-cypher 轉譯輸出。
    # 為什麼：避免各層直接操作鬆散 dict，降低欄位漂移風險。
    intent_analysis: IntentAnalysis = Field(default_factory=IntentAnalysis)
    cypher_query: str = ''
    explanation: str | None = None


class GraphQueryTrace(BaseModel):
    # 目的：記錄圖譜查詢過程稽核資訊。
    # 為什麼：醫療型問答需可追溯查詢語句、錯誤原因與命中結果。
    ok: bool = False
    user_query: str = ''
    raw_cypher_query: str = ''
    safe_cypher_query: str = ''
    error_code: str | None = None
    error_message: str | None = None
    hit_count: int = 0
    elapsed_ms: int = 0
    intent_analysis: IntentAnalysis = Field(default_factory=IntentAnalysis)


class GraphQueryResult(BaseModel):
    # 目的：封裝 GraphRAG Phase 1 查詢輸出。
    # 為什麼：先交付可觀測查詢層，供後續 Guardrails/回答層串接。
    trace: GraphQueryTrace
    rows: list[dict] = Field(default_factory=list)


class PatientContextSummary(BaseModel):
    # 目的：提供回答階段可用的病患上下文摘要。
    # 為什麼：腎友問答需帶入個人病史與近期狀態，避免只回通用衛教。
    patient_id: str | None = None
    patient_code: str | None = None
    display_name: str | None = None
    is_diabetic: bool = False
    diagnosis: str | None = None
    med_history: str | None = None
    dry_weight_kg: float | None = None
    recent_weight_kg: float | None = None
    recent_glucose_mg_dl: int | None = None
    two_day_weight_change_kg: float | None = None
    latest_dialysis_date: str | None = None
    latest_dialysis_status: str | None = None
    open_follow_up_count: int = 0
    has_recent_monitoring: bool = False


class GuardrailDecision(BaseModel):
    # 目的：封裝 Guardrails 規則命中與處置結果。
    # 為什麼：醫療風險問題需可追溯命中規則與最終安全動作。
    blocked: bool = False
    risk_level: str = 'normal'
    reason_code: str | None = None
    guidance_text: str | None = None
    fallback_reason: str | None = None


class GraphAnswerResult(BaseModel):
    # 目的：封裝 GraphRAG 問答完整輸出。
    # 為什麼：整合圖譜、病患上下文與 Guardrails 後需有穩定回傳介面。
    answer_text: str = ''
    trace: GraphQueryTrace
    rows: list[dict] = Field(default_factory=list)
    patient_context: PatientContextSummary = Field(default_factory=PatientContextSummary)
    guardrail_decision: GuardrailDecision = Field(default_factory=GuardrailDecision)
