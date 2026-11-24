from __future__ import annotations

from src.core.config import settings
from src.models import GraphIngestJob, HealthEducationContent
from src.services.graphrag.graph_ingest_service import GraphIngestService


def test_graph_ingest_service_success_writes_job(db, monkeypatch) -> None:
    # 目的：驗證 approved 內容可完成抽取、驗證與寫入流程。
    # 為什麼：Phase 4 核心是成功路徑要留下 success job 與可追溯紀錄。
    content = HealthEducationContent(
        title='低鉀飲食重點',
        source_name='renal-site',
        source_url='https://renal.site/low-k',
        summary='香蕉要控制份量',
        tags=['飲食'],
        status='approved',
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    service = GraphIngestService()
    monkeypatch.setattr(service, '_extract_structured_payload', lambda **_kwargs: {
        'nodes': [
            {'id': 'food_1', 'label': 'Food', 'name': '香蕉', 'properties': {'risk_level': 'medium'}},
            {'id': 'rule_1', 'label': 'Dietary_Rule', 'name': '低鉀控制', 'properties': {}},
        ],
        'relations': [
            {'type': 'RESTRICTED_BY', 'from_id': 'food_1', 'to_id': 'rule_1', 'properties': {}},
        ],
    })
    monkeypatch.setattr(service, '_execute_cypher_tasks', lambda **_kwargs: None)

    result = service.ingest_approved_health_education(db=db, content=content)

    assert result.get('ok') is True
    assert result.get('job', {}).get('status') == 'success'
    job_row = db.query(GraphIngestJob).filter(GraphIngestJob.source_id == str(content.id)).first()
    assert job_row is not None
    assert str(job_row.status or '') == 'success'


def test_graph_ingest_service_manual_mode_skips_auto_write(db, monkeypatch) -> None:
    # 目的：驗證手動模式不會在 approve 背景 ingest 時自動寫入 Neo4j。
    # 為什麼：避免低品質抽取直接污染圖譜，需由人工在 UI 按「再做」才寫入。
    content = HealthEducationContent(
        title='手動模式測試',
        source_name='renal-site',
        source_url='https://renal.site/manual-mode',
        summary='手動模式',
        tags=['測試'],
        status='approved',
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    service = GraphIngestService()
    monkeypatch.setattr(settings, 'HEALTH_EDUCATION_GRAPH_INGEST_AUTO_APPLY', False, raising=False)
    monkeypatch.setattr(service, '_extract_structured_payload', lambda **_kwargs: {
        'nodes': [
            {'id': 'food_1', 'label': 'Food', 'name': '香蕉', 'properties': {}},
        ],
        'relations': [],
    })

    execute_called = {'value': False}

    def _mark_execute_called(**_kwargs):
        execute_called['value'] = True

    monkeypatch.setattr(service, '_execute_cypher_tasks', _mark_execute_called)

    result = service.ingest_approved_health_education(db=db, content=content)

    assert result.get('ok') is True
    assert execute_called['value'] is False


def test_graph_ingest_service_auto_mode_executes_write(db, monkeypatch) -> None:
    # 目的：驗證自動模式會在 approve 背景 ingest 時寫入 Neo4j。
    # 為什麼：仍需保留可由環境變數啟用的全自動模式。
    content = HealthEducationContent(
        title='自動模式測試',
        source_name='renal-site',
        source_url='https://renal.site/auto-mode',
        summary='自動模式',
        tags=['測試'],
        status='approved',
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    service = GraphIngestService()
    monkeypatch.setattr(settings, 'HEALTH_EDUCATION_GRAPH_INGEST_AUTO_APPLY', True, raising=False)
    monkeypatch.setattr(service, '_extract_structured_payload', lambda **_kwargs: {
        'nodes': [
            {'id': 'food_1', 'label': 'Food', 'name': '香蕉', 'properties': {}},
        ],
        'relations': [],
    })

    execute_called = {'value': False}

    def _mark_execute_called(**_kwargs):
        execute_called['value'] = True

    monkeypatch.setattr(service, '_execute_cypher_tasks', _mark_execute_called)

    result = service.ingest_approved_health_education(db=db, content=content)

    assert result.get('ok') is True
    assert execute_called['value'] is True


def test_graph_ingest_service_invalid_label_to_review_required(db, monkeypatch) -> None:
    # 目的：驗證不合法節點標籤會轉入 review_required。
    # 為什麼：schema 驗證失敗時不可直接寫入圖譜，需進人工覆核佇列。
    content = HealthEducationContent(
        title='錯誤資料',
        source_name='renal-site',
        source_url='https://renal.site/bad',
        summary='測試資料',
        tags=['測試'],
        status='approved',
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    service = GraphIngestService()
    monkeypatch.setattr(service, '_extract_structured_payload', lambda **_kwargs: {
        'nodes': [
            {'id': 'x1', 'label': 'UnknownLabel', 'name': 'bad-node', 'properties': {}},
        ],
        'relations': [],
    })

    result = service.ingest_approved_health_education(db=db, content=content)

    assert result.get('ok') is False
    assert result.get('job', {}).get('status') == 'review_required'
    assert result.get('job', {}).get('error_code') == 'node_label_not_allowed'
