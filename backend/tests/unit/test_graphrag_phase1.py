from __future__ import annotations

import importlib

from src.services.graphrag.cypher_guard_service import CypherGuardService
from src.services.graphrag.models import IntentAnalysis, TextToCypherResult
from src.services.graphrag.renal_graphrag_service import RenalGraphRagService

graphrag_module = importlib.import_module('src.services.graphrag.renal_graphrag_service')


def test_cypher_guard_rejects_write_operation() -> None:
    service = CypherGuardService()

    is_safe, safe_query, error_code = service.validate_and_normalize(
        cypher_query='MATCH (f:Food) CREATE (x:Test {id: "x1"}) RETURN x'
    )

    assert is_safe is False
    assert safe_query == ''
    assert error_code == 'write_operation_detected'


def test_cypher_guard_appends_limit_when_missing() -> None:
    service = CypherGuardService()

    is_safe, safe_query, error_code = service.validate_and_normalize(
        cypher_query='MATCH (f:Food) RETURN f'
    )

    assert is_safe is True
    assert error_code is None
    assert 'LIMIT' in safe_query


def test_renal_graphrag_service_returns_guard_rejection(monkeypatch) -> None:
    # 目的：驗證 guard 拒絕時，服務會回傳可追溯的錯誤碼。
    # 為什麼：GraphRAG 主線需先保證查詢安全，再進入圖譜查詢。
    sample_parse = TextToCypherResult(
        intent_analysis=IntentAnalysis(is_red_flag=False),
        cypher_query='MATCH (f:Food) CREATE (x:Bad) RETURN x',
    )
    monkeypatch.setattr(graphrag_module.text_to_cypher_service, 'parse_query', lambda **_kwargs: sample_parse)

    service = RenalGraphRagService()
    result = service.query_graph(user_query='測試不安全查詢')

    assert result.trace.ok is False
    assert result.trace.error_code == 'write_operation_detected'
    assert result.rows == []


def test_renal_graphrag_service_executes_safe_query(monkeypatch) -> None:
    # 目的：驗證安全查詢可被執行並返回命中數。
    # 為什麼：Phase 1 需先交付可用且可觀測的圖譜查詢能力。
    sample_parse = TextToCypherResult(
        intent_analysis=IntentAnalysis(is_red_flag=False, target_food_or_topic=['香蕉']),
        cypher_query='MATCH (f:Food) WHERE f.name CONTAINS "香蕉" RETURN f LIMIT 3',
    )
    monkeypatch.setattr(graphrag_module.text_to_cypher_service, 'parse_query', lambda **_kwargs: sample_parse)
    monkeypatch.setattr(
        graphrag_module.neo4j_graph_client,
        'execute_read_query',
        lambda **_kwargs: ([{'f': {'id': 'food_001', 'name': '香蕉'}}], 12),
    )

    service = RenalGraphRagService()
    result = service.query_graph(user_query='洗腎可以吃香蕉嗎')

    assert result.trace.ok is True
    assert result.trace.hit_count == 1
    assert result.trace.elapsed_ms == 12
    assert len(result.rows) == 1
