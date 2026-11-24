from __future__ import annotations

import json

from src.core.logging import get_logger
from src.services.graphrag.models import GraphQueryResult, GuardrailDecision, PatientContextSummary
from src.services.llm_client import LLMClient

logger = get_logger(__name__)

LLM_UNAVAILABLE_HINT = '模型尚未連接'
MAX_EVIDENCE_ROWS = 5

GRAPH_RAG_ANSWER_SYSTEM_PROMPT = """
你是腎臟照護衛教助理。請根據「使用者問題」、「圖譜證據」、「病患上下文」與「安全指引」整合回覆。

輸出要求：
1) 使用繁體中文。
2) 先回答使用者問題，再給可執行建議。
3) 必要時引用病患上下文（糖尿病、近期血糖、體重變化、追蹤案件）做個人化提醒。
4) 若安全指引提供 guidance_text，必須納入回覆。
5) 不要直接貼原始 JSON，不要輸出程式碼區塊。
6) 避免診斷與處方，結尾加上「以上為衛教與自我照護建議，實際處置請以腎臟科醫療團隊評估為準。」
""".strip()


class AnswerAssemblerService:
    # 目的：將圖譜證據、病患上下文與 Guardrails 組裝為最終回覆。
    # 為什麼：回答輸出需一致可控，避免不同入口各自拼接造成內容漂移。

    def __init__(self) -> None:
        self._llm_client = LLMClient()

    def compose_answer(
        self,
        *,
        user_query: str,
        graph_query_result: GraphQueryResult,
        patient_context: PatientContextSummary,
        guardrail_decision: GuardrailDecision,
    ) -> str:
        # 目的：產生可直接回覆給腎友的最終文字。
        # 為什麼：同時納入風險判斷與個人化上下文，滿足 GraphRAG Phase 2 要求。
        logger.info(
            'graphrag.answer_assembler.start',
            blocked=bool(guardrail_decision.blocked),
            evidence_row_count=len(graph_query_result.rows or []),
            has_patient_context=bool(str(getattr(patient_context, 'patient_id', '') or '').strip()),
        )
        if guardrail_decision.blocked:
            blocked_guidance = str(guardrail_decision.guidance_text or '').strip()
            logger.info('graphrag.answer_assembler.blocked_return', reason_code=str(guardrail_decision.reason_code or ''))
            return blocked_guidance or '⚠️ 目前狀況有風險，請立即聯絡醫療團隊。'

        fallback_answer = self._compose_rule_based_answer(
            graph_query_result=graph_query_result,
            patient_context=patient_context,
            guardrail_decision=guardrail_decision,
        )
        llm_answer = self._compose_answer_with_llm(
            user_query=user_query,
            graph_query_result=graph_query_result,
            patient_context=patient_context,
            guardrail_decision=guardrail_decision,
        )
        if llm_answer:
            logger.info('graphrag.answer_assembler.llm_return', answer_length=len(llm_answer))
            return llm_answer

        logger.info('graphrag.answer_assembler.fallback_return', answer_length=len(fallback_answer))
        return fallback_answer

    def _compose_answer_with_llm(
        self,
        *,
        user_query: str,
        graph_query_result: GraphQueryResult,
        patient_context: PatientContextSummary,
        guardrail_decision: GuardrailDecision,
    ) -> str:
        # 目的：把圖譜證據與病患上下文交給 LLM 生成較自然且個人化的最終回覆。
        # 為什麼：純規則拼接容易直接曝光原始資料，需由模型做醫療衛教語氣整合。
        prompt_text = self._build_llm_prompt(
            user_query=user_query,
            graph_query_result=graph_query_result,
            patient_context=patient_context,
            guardrail_decision=guardrail_decision,
        )
        try:
            self._llm_client.init_for_session(session_id='graphrag-answer-assembler', preferred_tier='cloud')
            logger.info('graphrag.answer_assembler.llm.start', prompt_length=len(prompt_text),
            prompt=prompt_text[:1200])
            llm_output = str(self._llm_client.complete(prompt=prompt_text, tier='cloud') or '').strip()
            logger.info('graphrag.answer_assembler.llm.done', output_length=len(llm_output), output_preview=llm_output[:200])
        except Exception as error:
            logger.warning('graphrag.answer_assembler.llm.error', error=str(error)[:300])
            return ''
        if self._is_unusable_llm_answer(answer_text=llm_output):
            logger.warning('graphrag.answer_assembler.llm.unusable_output', output_preview=llm_output[:160])
            return ''
        return llm_output

    def _build_llm_prompt(
        self,
        *,
        user_query: str,
        graph_query_result: GraphQueryResult,
        patient_context: PatientContextSummary,
        guardrail_decision: GuardrailDecision,
    ) -> str:
        # 目的：建立 LLM 最終回答 prompt。
        # 為什麼：明確分離系統規範與輸入資料，降低回答格式飄移。
        evidence_rows = [row for row in (graph_query_result.rows or []) if isinstance(row, dict)][:MAX_EVIDENCE_ROWS]
        prompt_payload = {
            'user_query': str(user_query or '').strip(),
            'graph_evidence_rows': evidence_rows,
            'patient_context': patient_context.model_dump(),
            'guardrail': guardrail_decision.model_dump(),
            'query_trace': {
                'ok': bool(graph_query_result.trace.ok),
                'hit_count': int(graph_query_result.trace.hit_count or 0),
                'error_code': str(graph_query_result.trace.error_code or ''),
            },
        }
        return f'{GRAPH_RAG_ANSWER_SYSTEM_PROMPT}\n\n[輸入資料]\n{json.dumps(prompt_payload, ensure_ascii=False, indent=2)}\n\n請直接輸出給病患的最終回覆：'

    def _is_unusable_llm_answer(self, *, answer_text: str) -> bool:
        normalized_answer = str(answer_text or '').strip()
        if not normalized_answer:
            return True
        if LLM_UNAVAILABLE_HINT in normalized_answer:
            return True
        return False

    def _compose_rule_based_answer(
        self,
        *,
        graph_query_result: GraphQueryResult,
        patient_context: PatientContextSummary,
        guardrail_decision: GuardrailDecision,
    ) -> str:
        # 目的：在 LLM 不可用時回退為可讀且安全的規則式回答。
        # 為什麼：確保關鍵問答路徑不因模型不可用而中斷。
        answer_lines: list[str] = []
        answer_lines.append('根據腎友知識圖譜整理如下：')
        evidence_lines = self._build_evidence_lines(rows=graph_query_result.rows)
        if evidence_lines:
            answer_lines.extend(evidence_lines)
        else:
            answer_lines.append('- 目前查無足夠圖譜證據，先提供保守建議。')

        context_lines = self._build_patient_context_lines(patient_context=patient_context)
        if context_lines:
            answer_lines.append('')
            answer_lines.append('您的近期狀態重點：')
            answer_lines.extend(context_lines)

        guidance_text = str(guardrail_decision.guidance_text or '').strip()
        if guidance_text:
            answer_lines.append('')
            answer_lines.append(guidance_text)

        answer_lines.append('')
        answer_lines.append('以上為衛教與自我照護建議，實際處置請以腎臟科醫療團隊評估為準。')
        final_answer = '\n'.join(line for line in answer_lines if line is not None).strip()
        logger.info('graphrag.answer_assembler.done', answer_length=len(final_answer), evidence_line_count=len(evidence_lines))
        return final_answer

    def _build_evidence_lines(self, *, rows: list[dict]) -> list[str]:
        evidence_lines: list[str] = []
        for row in (rows or [])[:3]:
            if not isinstance(row, dict):
                continue
            row_text = self._extract_row_text(row)
            if row_text:
                evidence_lines.append(f'- {row_text}')
        return evidence_lines

    def _build_patient_context_lines(self, *, patient_context: PatientContextSummary) -> list[str]:
        # 目的：把病患上下文摘要轉成可讀的條列說明。
        # 為什麼：個人化資訊若不明確呈現，醫護與病患都難以判讀回答差異來源。
        context_lines: list[str] = []
        if str(patient_context.display_name or '').strip():
            context_lines.append(f'- 對象：{str(patient_context.display_name or "")}')

        if bool(patient_context.is_diabetic):
            glucose_value = patient_context.recent_glucose_mg_dl
            if glucose_value is not None:
                context_lines.append(f'- 您為糖友，近期血糖約 {int(glucose_value)} mg/dL，請同步留意碳水與含糖飲食。')
            else:
                context_lines.append('- 您為糖友，請回報血糖並同步評估飲食與用藥。')

        if patient_context.two_day_weight_change_kg is not None:
            context_lines.append(f'- 近兩日體重變化 {float(patient_context.two_day_weight_change_kg):+.1f} 公斤。')

        if patient_context.open_follow_up_count > 0:
            context_lines.append(f'- 目前仍有 {int(patient_context.open_follow_up_count)} 件追蹤案件進行中。')

        if not patient_context.has_recent_monitoring:
            context_lines.append('- 目前缺少近期監測資料，建議補上血壓、體重（糖友加血糖）以提高建議精準度。')
        return context_lines

    def _extract_row_text(self, row: dict) -> str:
        preferred_keys = ('advice', 'content', 'description', 'summary', 'short_answer', 'name', 'title')
        for key in preferred_keys:
            value = row.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        for value in row.values():
            if isinstance(value, dict):
                for key in preferred_keys:
                    nested_value = value.get(key)
                    if isinstance(nested_value, str) and nested_value.strip():
                        return nested_value.strip()
        return json.dumps(row, ensure_ascii=False)


answer_assembler_service = AnswerAssemblerService()
