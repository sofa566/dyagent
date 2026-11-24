from __future__ import annotations

import src.services.health_education_service as health_education_module
from src.models import GraphIngestJob, HealthEducationContent


def _ensure_graph_ingest_tables(db) -> None:
    HealthEducationContent.__table__.create(bind=db.bind, checkfirst=True)
    GraphIngestJob.__table__.create(bind=db.bind, checkfirst=True)


def test_approved_content_ingest_success(db, monkeypatch):
    # 目的：驗證 approved 內容可成功觸發入圖譜流程。
    # 為什麼：核准後需自動更新圖譜，否則知識庫與審核流程會失聯。
    _ensure_graph_ingest_tables(db)
    content = HealthEducationContent(
        title='低鉀飲食提醒',
        source_name='renal-site',
        source_url='https://renal.site/graph-ingest-success',
        summary='低鉀飲食重點',
        tags=['飲食'],
        status='draft',
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    monkeypatch.setattr(
        health_education_module.graph_ingest_service,
        '_extract_structured_payload',
        lambda **_kwargs: {
            'nodes': [
                {'id': 'food_1', 'label': 'Food', 'name': '香蕉', 'properties': {'risk_level': 'medium'}},
                {'id': 'rule_1', 'label': 'Dietary_Rule', 'name': '低鉀控制', 'properties': {}},
            ],
            'relations': [
                {'type': 'RESTRICTED_BY', 'from_id': 'food_1', 'to_id': 'rule_1', 'properties': {}},
            ],
        },
    )
    monkeypatch.setattr(health_education_module.graph_ingest_service, '_execute_cypher_tasks', lambda **_kwargs: None)

    approve_result = health_education_module.health_education_service.approve_content(
        db=db,
        content_id=str(content.id),
        current_user=None,
    )

    assert approve_result.get('item', {}).get('status') == 'approved'
    assert approve_result.get('graph_ingest', {}).get('ok') is True
    assert approve_result.get('graph_ingest', {}).get('queued') is True
    job_id = str(approve_result.get('graph_ingest', {}).get('job', {}).get('id') or '').strip()
    assert job_id

    persisted_job = db.query(GraphIngestJob).filter(GraphIngestJob.id == job_id).first()
    assert persisted_job is not None
    health_education_module.graph_ingest_service._run_ingest_pipeline(db=db, content=content, job=persisted_job)
    db.expire_all()
    persisted_job = db.query(GraphIngestJob).filter(GraphIngestJob.id == job_id).first()
    assert persisted_job is not None
    assert str(persisted_job.status or '') == 'success'


def test_approved_content_ingest_validation_failure_moves_review_queue(db, monkeypatch):
    # 目的：驗證抽取結果不合法時會進 review_required 佇列。
    # 為什麼：schema 驗證失敗不能入正式圖譜，需留待人工覆核。
    _ensure_graph_ingest_tables(db)
    content = HealthEducationContent(
        title='高磷飲食提醒',
        source_name='renal-site',
        source_url='https://renal.site/graph-ingest-review',
        summary='高磷食物避免原則',
        tags=['飲食'],
        status='draft',
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    monkeypatch.setattr(
        health_education_module.graph_ingest_service,
        '_extract_structured_payload',
        lambda **_kwargs: {
            'nodes': [
                {'id': 'bad_1', 'label': 'InvalidLabel', 'name': '未知節點', 'properties': {}},
            ],
            'relations': [],
        },
    )

    approve_result = health_education_module.health_education_service.approve_content(
        db=db,
        content_id=str(content.id),
        current_user=None,
    )

    assert approve_result.get('item', {}).get('status') == 'approved'
    assert approve_result.get('graph_ingest', {}).get('ok') is True
    assert approve_result.get('graph_ingest', {}).get('queued') is True
    job_id = str(approve_result.get('graph_ingest', {}).get('job', {}).get('id') or '').strip()
    assert job_id

    persisted_job = db.query(GraphIngestJob).filter(GraphIngestJob.id == job_id).first()
    assert persisted_job is not None
    health_education_module.graph_ingest_service._run_ingest_pipeline(db=db, content=content, job=persisted_job)
    db.expire_all()
    persisted_job = db.query(GraphIngestJob).filter(GraphIngestJob.id == job_id).first()
    assert persisted_job is not None
    assert str(persisted_job.status or '') == 'review_required'
    assert str(persisted_job.error_code or '') == 'node_label_not_allowed'
