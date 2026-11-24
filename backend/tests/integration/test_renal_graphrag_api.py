from __future__ import annotations

import importlib

from src.services.graphrag.models import IntentAnalysis, TextToCypherResult

graphrag_module = importlib.import_module('src.services.graphrag.renal_graphrag_service')


def test_renal_graphrag_red_flag_hits_guardrails(db, monkeypatch):
    # 目的：驗證紅旗症狀問題會命中 Guardrails 並回傳受控安全建議。
    # 為什麼：腎友危急情境必須優先安全處置，不能落入一般自由回答。
    monkeypatch.setattr(
        graphrag_module.text_to_cypher_service,
        'parse_query',
        lambda **_kwargs: TextToCypherResult(
            intent_analysis=IntentAnalysis(is_red_flag=True, urgency_level='立即就醫', detected_symptoms=['廔管無震動']),
            cypher_query='MATCH (s:Symptom)-[:MAY_ESCALATE_TO]->(rf:RedFlag) RETURN rf LIMIT 3',
        ),
    )
    monkeypatch.setattr(
        graphrag_module.neo4j_graph_client,
        'execute_read_query',
        lambda **_kwargs: ([{'advice': '立即就醫'}], 8),
    )

    answer_result = graphrag_module.renal_graphrag_service.answer_question(
        db=db,
        user_query='廔管沒有震動怎麼辦',
        patient_id=None,
        line_user_id=None,
    )

    assert answer_result.guardrail_decision.blocked is True
    assert answer_result.guardrail_decision.reason_code == 'red_flag_detected'
    assert '立即就醫' in str(answer_result.answer_text or '')


def test_renal_graphrag_blocks_write_cypher(monkeypatch):
    # 目的：驗證 text-to-cypher 若產生寫入語句會被查詢防護拒絕。
    # 為什麼：醫療圖譜問答路徑只允許唯讀查詢，避免資料被誤寫入。
    monkeypatch.setattr(
        graphrag_module.text_to_cypher_service,
        'parse_query',
        lambda **_kwargs: TextToCypherResult(
            intent_analysis=IntentAnalysis(is_red_flag=False),
            cypher_query='MATCH (f:Food) CREATE (x:Bad) RETURN x',
        ),
    )

    query_result = graphrag_module.renal_graphrag_service.query_graph(user_query='測試寫入語句')
    assert query_result.trace.ok is False
    assert query_result.trace.error_code == 'write_operation_detected'
