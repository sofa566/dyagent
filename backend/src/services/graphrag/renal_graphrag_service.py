from __future__ import annotations

from sqlalchemy.orm import Session

from src.core.logging import get_logger
from src.services.graphrag.answer_assembler_service import answer_assembler_service
from src.services.graphrag.cypher_guard_service import cypher_guard_service
from src.services.graphrag.guardrails_service import guardrails_service
from src.services.graphrag.models import GraphAnswerResult, GraphQueryResult, GraphQueryTrace
from src.services.graphrag.neo4j_client import neo4j_graph_client
from src.services.graphrag.patient_context_service import patient_context_service
from src.services.graphrag.text_to_cypher_service import text_to_cypher_service

logger = get_logger(__name__)


class RenalGraphRagService:
    # 目的：封裝腎友 GraphRAG Phase 1 查詢主流程。
    # 為什麼：集中 text-to-cypher、查詢防護與 Neo4j 執行，提供可觀測輸出。

    def query_graph(self, *, user_query: str) -> GraphQueryResult:
        # 目的：執行腎友問題的圖譜查詢流程並回傳稽核與命中資料。
        # 為什麼：Phase 1 先交付可用查詢骨幹，作為後續 Guardrails 與回答層基礎。
        normalized_user_query = str(user_query or '').strip()
        logger.info('graphrag.query_graph.start', user_query_preview=normalized_user_query[:120])
        parsed_output = text_to_cypher_service.parse_query(user_query=normalized_user_query)
        raw_cypher_query = str(parsed_output.cypher_query or '').strip()
        logger.info(
            'graphrag.query_graph.text2cypher.done',
            has_raw_cypher=bool(raw_cypher_query),
            is_red_flag=bool(getattr(parsed_output.intent_analysis, 'is_red_flag', False)),
            urgency_level=str(getattr(parsed_output.intent_analysis, 'urgency_level', '') or ''),
            detected_symptom_count=len(getattr(parsed_output.intent_analysis, 'detected_symptoms', []) or []),
            target_topic_count=len(getattr(parsed_output.intent_analysis, 'target_food_or_topic', []) or []),
        )
        trace = GraphQueryTrace(
            ok=False,
            user_query=normalized_user_query,
            raw_cypher_query=raw_cypher_query,
            intent_analysis=parsed_output.intent_analysis,
        )

        is_query_safe, safe_cypher_query, error_code = cypher_guard_service.validate_and_normalize(cypher_query=raw_cypher_query)
        if not is_query_safe:
            trace.error_code = str(error_code or 'cypher_guard_rejected')
            trace.error_message = 'Cypher 安全檢查未通過'
            logger.warning(
                'graphrag.query_graph.rejected_by_guard',
                error_code=trace.error_code,
                raw_cypher_preview=raw_cypher_query[:200],
            )
            return GraphQueryResult(trace=trace, rows=[])

        trace.safe_cypher_query = safe_cypher_query
        try:
            rows, elapsed_ms = neo4j_graph_client.execute_read_query(cypher_query=safe_cypher_query)
        except Exception as error:
            trace.error_code = 'neo4j_query_failed'
            trace.error_message = str(error)[:300]
            logger.warning('graphrag.query_graph.neo4j_failed', error=trace.error_message)
            return GraphQueryResult(trace=trace, rows=[])

        trace.ok = True
        trace.hit_count = len(rows)
        trace.elapsed_ms = int(elapsed_ms)
        logger.info('graphrag.query_graph.ok', hit_count=trace.hit_count, elapsed_ms=trace.elapsed_ms)
        return GraphQueryResult(trace=trace, rows=rows)

    def answer_question(
        self,
        *,
        db: Session,
        user_query: str,
        patient_id: str | None = None,
        line_user_id: str | None = None,
    ) -> GraphAnswerResult:
        # 目的：執行完整 GraphRAG pipeline 並回傳可直接輸出的回答。
        # 為什麼：統一 LINE/Chat 入口使用同一套圖譜查詢、上下文與 Guardrails 決策。
        normalized_user_query = str(user_query or '').strip()
        logger.info(
            'graphrag.answer.start',
            user_query_preview=normalized_user_query[:120],
            has_patient_id=bool(str(patient_id or '').strip()),
            has_line_user_id=bool(str(line_user_id or '').strip()),
        )
        graph_query_result = self.query_graph(user_query=normalized_user_query)
        logger.info(
            'graphrag.answer.graph_query.done',
            graph_ok=bool(graph_query_result.trace.ok),
            hit_count=int(graph_query_result.trace.hit_count or 0),
            error_code=str(graph_query_result.trace.error_code or ''),
        )
        patient_context = patient_context_service.build_context(
            db=db,
            patient_id=str(patient_id or '').strip() or None,
            line_user_id=str(line_user_id or '').strip() or None,
        )
        logger.info(
            'graphrag.answer.patient_context.done',
            has_patient_context=bool(str(getattr(patient_context, 'patient_id', '') or '').strip()),
            is_diabetic=bool(getattr(patient_context, 'is_diabetic', False)),
            has_recent_monitoring=bool(getattr(patient_context, 'has_recent_monitoring', False)),
            open_follow_up_count=int(getattr(patient_context, 'open_follow_up_count', 0) or 0),
        )
        guardrail_decision = guardrails_service.evaluate(
            user_query=normalized_user_query,
            graph_query_result=graph_query_result,
            patient_context=patient_context,
        )
        logger.info(
            'graphrag.answer.guardrail.done',
            blocked=bool(guardrail_decision.blocked),
            risk_level=str(guardrail_decision.risk_level or ''),
            reason_code=str(guardrail_decision.reason_code or ''),
            fallback_reason=str(guardrail_decision.fallback_reason or ''),
        )
        answer_text = answer_assembler_service.compose_answer(
            user_query=normalized_user_query,       # 使用者問題
            graph_query_result=graph_query_result,  # 圖譜查詢結果
            patient_context=patient_context,        # 病患上下文
            guardrail_decision=guardrail_decision,  # 安全指引判斷
        )
        logger.info(
            'graphrag.answer.assembled',
            answer_length=len(str(answer_text or '')),
            evidence_row_count=len(graph_query_result.rows or []),
        )
        return GraphAnswerResult(
            answer_text=answer_text,
            trace=graph_query_result.trace,
            rows=graph_query_result.rows,
            patient_context=patient_context,
            guardrail_decision=guardrail_decision,
        )


renal_graphrag_service = RenalGraphRagService()
