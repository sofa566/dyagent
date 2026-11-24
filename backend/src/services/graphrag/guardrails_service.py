from __future__ import annotations

from src.core.logging import get_logger
from src.services.graphrag.models import GraphQueryResult, GuardrailDecision, PatientContextSummary

logger = get_logger(__name__)


class GuardrailsService:
    # 目的：集中醫療安全規則判斷。
    # 為什麼：高風險情境需先套用受控規則，避免模型自由生成造成風險。

    def evaluate(
        self,
        *,
        user_query: str,
        graph_query_result: GraphQueryResult,
        patient_context: PatientContextSummary,
    ) -> GuardrailDecision:
        # 目的：依意圖、病患狀態與圖譜證據輸出 Guardrails 判斷。
        # 為什麼：Phase 2 要求紅旗、禁忌與證據不足皆需明確處置。
        query_text = str(user_query or '').strip()
        intent = graph_query_result.trace.intent_analysis
        logger.info(
            'graphrag.guardrails.start',
            is_red_flag=bool(getattr(intent, 'is_red_flag', False)),
            urgency_level=str(getattr(intent, 'urgency_level', '') or ''),
            evidence_row_count=len(graph_query_result.rows or []),
            has_patient_context=bool(str(getattr(patient_context, 'patient_id', '') or '').strip()),
        )

        if bool(getattr(intent, 'is_red_flag', False)) or str(getattr(intent, 'urgency_level', '') or '') == '立即就醫':
            logger.info('graphrag.guardrails.red_flag_blocked')
            return GuardrailDecision(
                blocked=True,
                risk_level='critical',
                reason_code='red_flag_detected',
                guidance_text='⚠️ 偵測到危急症狀，請立即就醫或聯絡透析中心，不要等待線上回覆。',
            )

        if self._is_contraindicated_query(query_text=query_text):
            logger.info('graphrag.guardrails.contraindicated_blocked')
            return GuardrailDecision(
                blocked=True,
                risk_level='high',
                reason_code='contraindicated_advice',
                guidance_text='此問題涉及停藥或自行中止透析等高風險決策，請立即與腎臟科醫師確認。',
            )

        if self._needs_urgent_follow_up(patient_context=patient_context):
            logger.info('graphrag.guardrails.urgent_follow_up')
            return GuardrailDecision(
                blocked=False,
                risk_level='high',
                reason_code='rapid_weight_gain',
                guidance_text='近兩日體重上升偏快，請儘速回診並確認乾體重與脫水目標。',
            )

        if len(graph_query_result.rows or []) == 0:
            logger.info('graphrag.guardrails.evidence_insufficient')
            return GuardrailDecision(
                blocked=False,
                risk_level='medium',
                reason_code='evidence_insufficient',
                fallback_reason='graph_no_evidence',
                guidance_text='目前圖譜證據不足，建議先採保守原則並與護理師確認。',
            )

        logger.info('graphrag.guardrails.pass')
        return GuardrailDecision(blocked=False, risk_level='normal')

    def _is_contraindicated_query(self, *, query_text: str) -> bool:
        keywords = ('停藥', '不用洗腎', '停止透析', '不回診', '自行調藥', '自己停藥')
        normalized_text = str(query_text or '').strip().lower()
        if not normalized_text:
            return False
        return any(keyword in normalized_text for keyword in keywords)

    def _needs_urgent_follow_up(self, *, patient_context: PatientContextSummary) -> bool:
        two_day_weight_change = patient_context.two_day_weight_change_kg
        if two_day_weight_change is None:
            return False
        return float(two_day_weight_change) >= 3.0


guardrails_service = GuardrailsService()
