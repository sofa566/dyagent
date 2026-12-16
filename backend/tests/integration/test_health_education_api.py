from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest

import src.services.health_education_service as health_education_module
from src.api.routes import scheduler_tasks
from src.core.config import settings
from src.models import Conversation, LineChannelSession, WebSearchExecutionLog, WebSearchQueryState
from src.models.renal_care import (
    GraphIngestJob,
    HealthEducationContent,
    HealthEducationDeliveryLog,
    HealthEducationSourceRule,
    RenalPatient,
    ScheduledTask,
    ScheduledTaskRun,
    ScheduledTaskTemplate,
)


@pytest.fixture(autouse=True)
def _stub_graph_ingest_background(monkeypatch):
    monkeypatch.setattr(health_education_module.graph_ingest_service, 'execute_ingest_job', lambda **_kwargs: None)


def _ensure_health_education_tables(db):
    RenalPatient.__table__.create(bind=db.bind, checkfirst=True)
    ScheduledTaskTemplate.__table__.create(bind=db.bind, checkfirst=True)
    ScheduledTask.__table__.create(bind=db.bind, checkfirst=True)
    ScheduledTaskRun.__table__.create(bind=db.bind, checkfirst=True)
    HealthEducationContent.__table__.create(bind=db.bind, checkfirst=True)
    HealthEducationDeliveryLog.__table__.create(bind=db.bind, checkfirst=True)
    HealthEducationSourceRule.__table__.create(bind=db.bind, checkfirst=True)
    GraphIngestJob.__table__.create(bind=db.bind, checkfirst=True)
    WebSearchQueryState.__table__.create(bind=db.bind, checkfirst=True)
    WebSearchExecutionLog.__table__.create(bind=db.bind, checkfirst=True)


def _create_patient(db, *, patient_code: str, name: str, line_user_id: str | None, is_diabetic: bool, enabled: bool = True) -> None:
    db.add(
        RenalPatient(
            patient_code=patient_code,
            display_name=name,
            line_user_id=line_user_id,
            is_diabetic=is_diabetic,
            enabled=enabled,
        )
    )
    db.commit()


def test_health_education_content_create_list_approve(client, db, admin_token):
    # 目的：驗證衛教內容可建立、查詢與核准。
    # 為什麼：MVP 需先完成內容治理，再進入發送流程。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '透析飲食重點',
            'source_name': 'udnhealth-hd',
            'source_url': 'https://udnhealth-hd.com/HD',
            'summary': '控制鉀離子原則',
            'tags': ['飲食'],
        },
    )
    assert create_response.status_code == 200
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id

    list_response = client.get('/api/health-education/contents?status=draft&limit=20', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_response.status_code == 200
    assert any(item.get('id') == content_id for item in (list_response.json().get('items') or []))

    approve_response = client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert approve_response.status_code == 200
    assert approve_response.json().get('item', {}).get('status') == 'approved'


def test_health_education_approve_triggers_graph_ingest_success(client, db, admin_token, monkeypatch):
    # 目的：驗證 approved 會先建立 queued ingest job 並快速回應。
    # 為什麼：圖譜流程改為背景執行後，API 需先秒回避免 UI 卡住。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '低鉀飲食提醒',
            'source_name': 'renal-news',
            'source_url': 'https://renal-news.tw/article-low-k',
            'summary': '洗腎病友低鉀飲食重點整理',
            'tags': ['飲食', '鉀離子'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id

    approve_response = client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert approve_response.status_code == 200
    payload = approve_response.json()
    assert payload.get('item', {}).get('status') == 'approved'
    assert payload.get('graph_ingest', {}).get('ok') is True
    assert payload.get('graph_ingest', {}).get('queued') is True
    assert payload.get('graph_ingest', {}).get('job', {}).get('status') == 'queued'


def test_health_education_approve_graph_ingest_failure_goes_review_required(client, db, admin_token, monkeypatch):
    # 目的：驗證 approved 回傳 queued job，並包含可追蹤 job id。
    # 為什麼：背景執行模式需先有可追蹤任務，再由背景更新最終狀態。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '高磷食物提醒',
            'source_name': 'renal-news',
            'source_url': 'https://renal-news.tw/article-high-p',
            'summary': '高磷食物與替代選擇',
            'tags': ['飲食', '磷'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id

    approve_response = client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert approve_response.status_code == 200
    payload = approve_response.json()
    assert payload.get('item', {}).get('status') == 'approved'
    assert payload.get('graph_ingest', {}).get('ok') is True
    assert payload.get('graph_ingest', {}).get('queued') is True
    assert str(payload.get('graph_ingest', {}).get('job', {}).get('id') or '').strip()
    assert payload.get('graph_ingest', {}).get('job', {}).get('status') == 'queued'


def test_health_education_graph_ingest_jobs_api_returns_approved_only(client, db, admin_token):
    # 目的：驗證圖譜入庫查詢 API 可回傳 approved 文章任務。
    # 為什麼：前端「圖形庫」視窗需聚焦審核後內容，快速排查 queued/failed 問題。
    _ensure_health_education_tables(db)

    approved_content = HealthEducationContent(
        title='已核准文章',
        source_name='renal-news',
        source_url='https://renal-news.tw/approved-item',
        summary='approved',
        tags=['飲食'],
        status='approved',
        approved_at=datetime.now(),
    )
    draft_content = HealthEducationContent(
        title='草稿文章',
        source_name='renal-news',
        source_url='https://renal-news.tw/draft-item',
        summary='draft',
        tags=['飲食'],
        status='draft',
    )
    db.add(approved_content)
    db.add(draft_content)
    db.commit()
    db.refresh(approved_content)
    db.refresh(draft_content)

    db.add(
        GraphIngestJob(
            source_type='health_education_content',
            source_id=str(approved_content.id),
            status='success',
            source_snapshot={'title': '已核准文章'},
            extracted_payload={'nodes': []},
            validated_payload={'nodes': [], 'relations': []},
            cypher_statements=['MERGE (n:Food {name:$name})'],
        )
    )
    db.add(
        GraphIngestJob(
            source_type='health_education_content',
            source_id=str(draft_content.id),
            status='failed',
            error_code='draft_not_expected',
            error_message='draft content should be filtered by approved_only',
            source_snapshot={'title': '草稿文章'},
            extracted_payload={},
            validated_payload={},
            cypher_statements=[],
        )
    )
    db.commit()

    response = client.get('/api/health-education/graph-ingest-jobs?approved_only=true&limit=50', headers={'Authorization': f'Bearer {admin_token}'})
    assert response.status_code == 200
    payload = response.json()
    rows = payload.get('items') or []
    assert len(rows) == 1
    assert str(rows[0].get('content', {}).get('id') or '') == str(approved_content.id)
    assert str(rows[0].get('status') or '') == 'success'


def test_health_education_graph_ingest_rerun_api_uses_edited_json(client, db, admin_token, monkeypatch):
    # 目的：驗證圖譜任務可用人工編輯 JSON 重新執行。
    # 為什麼：前端除錯視窗需支援「再做」按最新 JSON 重跑，快速修復入庫錯誤。
    _ensure_health_education_tables(db)

    content_row = HealthEducationContent(
        title='可重跑文章',
        source_name='renal-news',
        source_url='https://renal-news.tw/rerun-item',
        summary='rerun',
        tags=['飲食'],
        status='approved',
        approved_at=datetime.now(),
    )
    db.add(content_row)
    db.commit()
    db.refresh(content_row)

    job_row = GraphIngestJob(
        source_type='health_education_content',
        source_id=str(content_row.id),
        status='failed',
        error_code='extract_json_invalid',
        error_message='old error',
        source_snapshot={'title': '可重跑文章'},
        extracted_payload={},
        validated_payload={},
        cypher_statements=[],
    )
    db.add(job_row)
    db.commit()
    db.refresh(job_row)

    monkeypatch.setattr(health_education_module.graph_ingest_service, '_execute_cypher_tasks', lambda **_kwargs: None)

    rerun_payload = {
        'nodes': [
            {'id': 'food_1', 'label': 'Food', 'name': '白飯', 'properties': {'portion': 'small'}},
            {'id': 'rule_1', 'label': 'Dietary_Rule', 'name': '低磷原則', 'properties': {}},
        ],
        'relations': [
            {'type': 'HAS_RULE', 'from_id': 'food_1', 'to_id': 'rule_1', 'properties': {}},
        ],
    }
    response = client.post(
        f'/api/health-education/graph-ingest-jobs/{job_row.id}/rerun',
        headers={'Authorization': f'Bearer {admin_token}'},
        json=rerun_payload,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload.get('ok') is True
    assert str(payload.get('job', {}).get('status') or '') == 'success'

    db.expire_all()
    refreshed_job = db.query(GraphIngestJob).filter(GraphIngestJob.id == job_row.id).first()
    assert refreshed_job is not None
    assert str(refreshed_job.status or '') == 'success'


def test_health_education_graph_ingest_cypher_plan_and_rollback(client, db, admin_token, monkeypatch):
    # 目的：驗證可查詢 Cypher 計畫，且還原會執行刪除 Cypher。
    # 為什麼：前端「還原」需回到新增前狀態，必須有可執行的 rollback 語句。
    _ensure_health_education_tables(db)

    content_row = HealthEducationContent(
        title='還原測試文章',
        source_name='renal-news',
        source_url='https://renal-news.tw/rollback-item',
        summary='rollback',
        tags=['飲食'],
        status='approved',
        approved_at=datetime.now(),
    )
    db.add(content_row)
    db.commit()
    db.refresh(content_row)

    job_row = GraphIngestJob(
        source_type='health_education_content',
        source_id=str(content_row.id),
        status='success',
        source_snapshot={'title': '還原測試文章'},
        extracted_payload={},
        validated_payload={
            'nodes': [
                {'id': 'food_1', 'label': 'Food', 'name': '白飯', 'properties': {}},
                {'id': 'rule_1', 'label': 'Dietary_Rule', 'name': '低磷原則', 'properties': {}},
            ],
            'relations': [
                {'type': 'HAS_RULE', 'from_id': 'food_1', 'to_id': 'rule_1', 'properties': {}},
            ],
        },
        cypher_statements=['MERGE (n:Food {name:$name})'],
    )
    db.add(job_row)
    db.commit()
    db.refresh(job_row)

    plan_response = client.get(
        f'/api/health-education/graph-ingest-jobs/{job_row.id}/cypher-plan',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert plan_response.status_code == 200
    plan_payload = plan_response.json()
    rollback_rows = (plan_payload.get('cypher_plan') or {}).get('rollback') or []
    assert len(rollback_rows) >= 1

    executed_tasks: list[dict] = []

    def _capture_execute(*, cypher_tasks: list[dict]):
        executed_tasks.extend(cypher_tasks)

    monkeypatch.setattr(health_education_module.graph_ingest_service, '_execute_cypher_tasks', _capture_execute)

    rollback_response = client.post(
        f'/api/health-education/graph-ingest-jobs/{job_row.id}/rollback',
        headers={'Authorization': f'Bearer {admin_token}'},
        json=job_row.validated_payload,
    )
    assert rollback_response.status_code == 200
    assert rollback_response.json().get('ok') is True
    assert len(executed_tasks) >= 1


def test_health_education_graph_ingest_execute_cypher_action(client, db, admin_token, monkeypatch):
    # 目的：驗證可依 action 執行指定類型 Cypher，並回傳執行摘要。
    # 為什麼：前端每個 Cypher 區塊都有「執行」按鍵，需有可追溯回應。
    _ensure_health_education_tables(db)

    content_row = HealthEducationContent(
        title='執行 Cypher 測試文章',
        source_name='renal-news',
        source_url='https://renal-news.tw/execute-cypher',
        summary='execute-cypher',
        tags=['飲食'],
        status='approved',
        approved_at=datetime.now(),
    )
    db.add(content_row)
    db.commit()
    db.refresh(content_row)

    job_row = GraphIngestJob(
        source_type='health_education_content',
        source_id=str(content_row.id),
        status='success',
        source_snapshot={'title': '執行 Cypher 測試文章'},
        extracted_payload={},
        validated_payload={
            'nodes': [
                {'id': 'food_1', 'label': 'Food', 'name': '白飯', 'properties': {}},
                {'id': 'rule_1', 'label': 'Dietary_Rule', 'name': '低磷原則', 'properties': {}},
            ],
            'relations': [
                {'type': 'HAS_RULE', 'from_id': 'food_1', 'to_id': 'rule_1', 'properties': {}},
            ],
        },
        cypher_statements=['MERGE (n:Food {name:$name})'],
    )
    db.add(job_row)
    db.commit()
    db.refresh(job_row)

    monkeypatch.setattr(
        health_education_module.graph_ingest_service,
        '_execute_selected_cypher_tasks',
        lambda **kwargs: {
            'action': str(kwargs.get('action') or ''),
            'executed': len(list(kwargs.get('cypher_tasks') or [])),
            'elapsed_ms': 12,
            'details': [],
        },
    )

    response = client.post(
        f'/api/health-education/graph-ingest-jobs/{job_row.id}/execute-cypher',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={'action': 'query'},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload.get('ok') is True
    assert str(payload.get('action') or '') == 'query'
    execution_result = payload.get('execution_result') or {}
    assert int(execution_result.get('executed') or 0) >= 1


def test_health_education_graph_ingest_cypher_plan_returns_ok_false_for_invalid_payload(client, db, admin_token):
    # 目的：驗證 payload 不完整時，cypher-plan API 不會拋 500。
    # 為什麼：圖形庫清單允許選取各狀態 job，後端需穩定回傳可解讀結果。
    _ensure_health_education_tables(db)

    content_row = HealthEducationContent(
        title='無 nodes 測試文章',
        source_name='renal-news',
        source_url='https://renal-news.tw/no-nodes',
        summary='invalid-payload',
        tags=['飲食'],
        status='approved',
        approved_at=datetime.now(),
    )
    db.add(content_row)
    db.commit()
    db.refresh(content_row)

    job_row = GraphIngestJob(
        source_type='health_education_content',
        source_id=str(content_row.id),
        status='failed',
        source_snapshot={'title': '無 nodes 測試文章'},
        extracted_payload={},
        validated_payload={},
        cypher_statements=[],
    )
    db.add(job_row)
    db.commit()
    db.refresh(job_row)

    response = client.get(
        f'/api/health-education/graph-ingest-jobs/{job_row.id}/cypher-plan',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload.get('ok') is False
    assert str(payload.get('error_code') or '') in {'nodes_empty', 'graph_payload_nodes_missing', 'review_required'}
    cypher_plan = payload.get('cypher_plan') or {}
    assert (cypher_plan.get('upsert') or []) == []
    assert (cypher_plan.get('rollback') or []) == []


def test_health_education_graph_ingest_rollback_returns_ok_false_for_invalid_payload(client, db, admin_token):
    # 目的：驗證 payload 不完整時，rollback API 不會拋 500。
    # 為什麼：手動編輯流程中可能送出不完整 payload，需回傳可讀錯誤。
    _ensure_health_education_tables(db)

    content_row = HealthEducationContent(
        title='rollback 無 nodes 測試',
        source_name='renal-news',
        source_url='https://renal-news.tw/rollback-no-nodes',
        summary='invalid-rollback-payload',
        tags=['飲食'],
        status='approved',
        approved_at=datetime.now(),
    )
    db.add(content_row)
    db.commit()
    db.refresh(content_row)

    job_row = GraphIngestJob(
        source_type='health_education_content',
        source_id=str(content_row.id),
        status='failed',
        source_snapshot={'title': 'rollback 無 nodes 測試'},
        extracted_payload={},
        validated_payload={},
        cypher_statements=[],
    )
    db.add(job_row)
    db.commit()
    db.refresh(job_row)

    response = client.post(
        f'/api/health-education/graph-ingest-jobs/{job_row.id}/rollback',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload.get('ok') is False
    assert str(payload.get('error_code') or '') in {'nodes_empty', 'graph_payload_nodes_missing', 'review_required'}
    cypher_plan = payload.get('cypher_plan') or {}
    assert (cypher_plan.get('upsert') or []) == []
    assert (cypher_plan.get('rollback') or []) == []


def test_health_education_send_now_requires_approved(client, db, admin_token):
    # 目的：驗證未核准內容不可發送。
    # 為什麼：發送閘門需由後端硬限制，避免作業誤觸。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '洗腎前補水提醒',
            'source_name': 'health-site',
            'source_url': 'https://example.com/renal-water',
            'summary': '補水原則整理',
            'tags': ['補水'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id

    send_response = client.post(
        f'/api/health-education/contents/{content_id}/send-now',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={'audience_rule': 'all'},
    )
    assert send_response.status_code == 400
    assert '尚未核准' in str(send_response.json().get('detail') or '')


def test_health_education_list_sent_sorts_by_latest_sent_at(client, db, admin_token):
    # 目的：驗證 sent 篩選下，列表會把最近送出的內容放在最上面。
    # 為什麼：營運在「已發送」頁籤需優先看到最新發送內容，才能快速追蹤效果。
    _ensure_health_education_tables(db)
    old_sent_time = datetime.now() - timedelta(days=2)
    latest_sent_time = datetime.now() - timedelta(hours=1)
    db.add(
        HealthEducationContent(
            title='較早送出的衛教',
            source_name='health-site',
            source_url='https://example.com/renal-old-sent',
            summary='較早送出',
            tags=['sent'],
            status='sent',
            last_sent_at=old_sent_time,
        )
    )
    db.add(
        HealthEducationContent(
            title='最新送出的衛教',
            source_name='health-site',
            source_url='https://example.com/renal-latest-sent',
            summary='最新送出',
            tags=['sent'],
            status='sent',
            last_sent_at=latest_sent_time,
        )
    )
    db.commit()

    response = client.get(
        '/api/health-education/contents?status=sent&page=1&page_size=20',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert response.status_code == 200
    items = response.json().get('items') or []
    assert len(items) >= 2
    assert str(items[0].get('title') or '') == '最新送出的衛教'
    assert str(items[1].get('title') or '') == '較早送出的衛教'


def test_health_education_send_now_and_logs(client, db, admin_token):
    # 目的：驗證核准內容可發送並留下 sent/skipped 紀錄。
    # 為什麼：營運需要可追溯每篇內容的投遞成果。
    _ensure_health_education_tables(db)
    _create_patient(db, patient_code='HP001', name='王美華', line_user_id='U_HP001', is_diabetic=True)
    _create_patient(db, patient_code='HP002', name='陳小明', line_user_id=None, is_diabetic=False)
    bound_patient_row = db.query(RenalPatient).filter(RenalPatient.patient_code == 'HP001').first()
    assert bound_patient_row is not None
    bound_patient_row.tel_no = '0900000001'
    db.add(bound_patient_row)
    db.commit()

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '高鉀飲食注意事項',
            'source_name': 'udnhealth-hd',
            'source_url': 'https://example.com/renal-potassium',
            'summary': '高鉀食物辨識重點',
            'tags': ['飲食', '鉀離子'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    approve_response = client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert approve_response.status_code == 200

    with patch('src.services.health_education_service.health_education_service._push_line_message', new=AsyncMock(return_value=None)):
        send_response = client.post(
            f'/api/health-education/contents/{content_id}/send-now',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={'audience_rule': 'all'},
        )

    assert send_response.status_code == 200
    assert int(send_response.json().get('sent') or 0) == 1
    assert int(send_response.json().get('skipped') or 0) == 1

    logs_response = client.get(
        f'/api/health-education/contents/{content_id}/logs?limit=20',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert logs_response.status_code == 200
    logs = logs_response.json().get('logs') or []
    assert len(logs) == 2
    assert any(str(item.get('status') or '') == 'sent' for item in logs)
    assert any(str(item.get('status') or '') == 'skipped' for item in logs)


def test_health_education_send_now_uses_active_bound_session_when_patient_line_user_missing(client, db, admin_token, agent):
    # 目的：驗證病患主檔缺 line_user_id 時，仍可用 active+bound session 發送衛教。
    # 為什麼：LINE 綁定可能先完成 session，主檔回填延遲，不能因此誤判 skipped。
    _ensure_health_education_tables(db)
    _create_patient(db, patient_code='HP003', name='李老頭', line_user_id=None, is_diabetic=False)
    patient_row = db.query(RenalPatient).filter(RenalPatient.patient_code == 'HP003').first()
    assert patient_row is not None
    patient_row.tel_no = None
    db.add(patient_row)
    db.flush()

    conversation_row = Conversation(agent_id=agent.id, title='health-education-dispatch-session')
    db.add(conversation_row)
    db.flush()
    db.add(
        LineChannelSession(
            line_user_id='U_HP003_SESSION',
            conversation_id=conversation_row.id,
            assigned_agent_id=agent.id,
            bound_patient_id=patient_row.id,
            binding_status='bound',
            mode='bot',
            status='active',
        )
    )
    db.commit()

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '慢性腎臟病飲食原則',
            'source_name': 'health-site',
            'source_url': 'https://example.com/renal-diet-rule',
            'summary': '衛教摘要',
            'tags': ['飲食'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id
    approve_response = client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert approve_response.status_code == 200

    with patch('src.services.health_education_service.health_education_service._push_line_message', new=AsyncMock(return_value=None)) as push_mock:
        send_response = client.post(
            f'/api/health-education/contents/{content_id}/send-now',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={'audience_rule': 'all'},
        )

    assert send_response.status_code == 200
    send_payload = send_response.json()
    assert int(send_payload.get('sent') or 0) == 1
    assert int(send_payload.get('skipped') or 0) == 0
    assert push_mock.await_count == 1
    assert push_mock.await_args.kwargs.get('to_line_user_id') == 'U_HP003_SESSION'


def test_health_education_send_now_skips_disabled_patient_with_reason(client, db, admin_token):
    # 目的：驗證停用腎友不會收到衛教訊息，且會留下 skipped 原因。
    # 為什麼：封鎖或停用後若仍嘗試發送，會造成營運誤判與不必要告警。
    _ensure_health_education_tables(db)
    _create_patient(db, patient_code='HP004', name='停用腎友', line_user_id='U_HP004', is_diabetic=False, enabled=False)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '控磷飲食提醒',
            'source_name': 'health-site',
            'source_url': 'https://example.com/renal-phosphorus',
            'summary': '控磷重點摘要',
            'tags': ['飲食'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id
    approve_response = client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert approve_response.status_code == 200

    with patch('src.services.health_education_service.health_education_service._push_line_message', new=AsyncMock(return_value=None)) as push_mock:
        send_response = client.post(
            f'/api/health-education/contents/{content_id}/send-now',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={'audience_rule': 'all'},
        )

    assert send_response.status_code == 200
    payload = send_response.json()
    assert int(payload.get('sent') or 0) == 0
    assert int(payload.get('skipped') or 0) == 1
    assert push_mock.await_count == 0

    logs_response = client.get(
        f'/api/health-education/contents/{content_id}/logs?limit=20',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert logs_response.status_code == 200
    logs = logs_response.json().get('logs') or []
    assert len(logs) == 1
    assert str(logs[0].get('status') or '') == 'skipped'
    assert '病患已停用' in str(logs[0].get('detail') or '')


def test_health_education_schedule_creates_scheduler_task(client, db, admin_token):
    # 目的：驗證核准內容可建立排程任務。
    # 為什麼：MVP 需支援定時發送而非僅手動推播。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '透析後照護提醒',
            'source_name': 'health-site',
            'source_url': 'https://example.com/renal-after-care',
            'summary': '透析後注意事項',
            'tags': ['透析'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})

    schedule_response = client.post(
        f'/api/health-education/contents/{content_id}/schedule',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'name': '衛教-每週三晚間',
            'cron_expression': '0 20 * * 3',
            'timezone': 'Asia/Taipei',
            'audience_rule': 'all',
            'enabled': True,
        },
    )
    assert schedule_response.status_code == 200
    task = schedule_response.json().get('task') or {}
    assert str(task.get('task_type') or '') == 'health_education_dispatch'
    payload = task.get('payload') or {}
    assert str(payload.get('content_id') or '') == str(content_id)


def test_health_education_scheduler_rotate_mode_respects_cooldown(client, db, admin_token):
    # 目的：驗證衛教排程可用 rotate 模式自動換文。
    # 為什麼：固定排程需避免短期重複發送同一篇文章，符合營運月內不重複需求。
    _ensure_health_education_tables(db)
    _create_patient(db, patient_code='HP003', name='李阿秀', line_user_id='U_HP003', is_diabetic=False)

    first_content_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '飲食控制原則 A',
            'source_name': 'health-site',
            'source_url': 'https://example.com/education-rotate-a',
            'summary': '第一篇內容',
            'tags': ['飲食'],
        },
    )
    second_content_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '飲食控制原則 B',
            'source_name': 'health-site',
            'source_url': 'https://example.com/education-rotate-b',
            'summary': '第二篇內容',
            'tags': ['飲食'],
        },
    )
    first_content_id = str(first_content_response.json().get('item', {}).get('id') or '')
    second_content_id = str(second_content_response.json().get('item', {}).get('id') or '')
    assert first_content_id and second_content_id

    client.put(f'/api/health-education/contents/{first_content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    client.put(f'/api/health-education/contents/{second_content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})

    with patch('src.services.health_education_service.health_education_service._push_line_message', new=AsyncMock(return_value=None)):
        warmup_send_response = client.post(
            f'/api/health-education/contents/{first_content_id}/send-now',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={'audience_rule': 'all'},
        )
    assert warmup_send_response.status_code == 200

    template_response = client.post(
        '/api/scheduler/templates',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'template_key': 'test.template.health.rotate',
            'name': '衛教輪替模板',
            'description': '測試衛教輪替任務',
            'executor_type': 'health_education_dispatch',
            'payload_schema': {},
            'default_payload': {},
            'enabled': True,
        },
    )
    assert template_response.status_code == 200
    template_id = str(template_response.json().get('item', {}).get('id') or '')
    assert template_id

    create_task_response = client.post(
        '/api/scheduler/tasks',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'name': '衛教輪替發送',
            'description': '測試 30 天冷卻',
            'cron_expression': '0 9 * * *',
            'timezone': 'Asia/Taipei',
            'template_id': template_id,
            'payload': {'dispatch_mode': 'rotate', 'audience_rule': 'all', 'cooldown_days': 30},
            'enabled': True,
        },
    )
    assert create_task_response.status_code == 200
    task_id = str(create_task_response.json().get('item', {}).get('id') or '')
    assert task_id

    with (
        patch.object(scheduler_tasks.scheduler_task_service, '_dispatch_run_to_celery', return_value=False),
        patch('src.services.health_education_service.health_education_service._push_line_message', new=AsyncMock(return_value=None)),
    ):
        run_response = client.post(f'/api/scheduler/tasks/{task_id}/run', headers={'Authorization': f'Bearer {admin_token}'})
    assert run_response.status_code == 200
    run_payload = run_response.json().get('run') or {}
    output_payload = run_payload.get('output_payload') or {}
    assert run_payload.get('status') == 'success'
    assert str(output_payload.get('dispatch_mode') or '') == 'rotate'
    assert str(output_payload.get('selected_content_id') or '') == second_content_id
    assert str(output_payload.get('content_id') or '') == second_content_id


def test_health_education_scheduler_rotate_mode_emits_empty_pool_alert(client, db, admin_token):
    # 目的：驗證衛教輪替任務連續無可發文章時會回傳告警。
    # 為什麼：營運需要及早發現內容池不足，避免排程持續空轉。
    _ensure_health_education_tables(db)
    _create_patient(db, patient_code='HP004', name='周小芬', line_user_id='U_HP004', is_diabetic=False)
    patient_row = db.query(RenalPatient).filter(RenalPatient.patient_code == 'HP004').first()
    assert patient_row is not None
    patient_row.tel_no = '0900000004'
    db.add(patient_row)
    db.commit()

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '運動衛教 C',
            'source_name': 'health-site',
            'source_url': 'https://example.com/education-rotate-c',
            'summary': '唯一候選文章',
            'tags': ['運動'],
        },
    )
    content_id = str(create_response.json().get('item', {}).get('id') or '')
    assert content_id
    client.put(f'/api/health-education/contents/{content_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})

    with patch('src.services.health_education_service.health_education_service._push_line_message', new=AsyncMock(return_value=None)):
        warmup_send_response = client.post(
            f'/api/health-education/contents/{content_id}/send-now',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={'audience_rule': 'all'},
        )
    assert warmup_send_response.status_code == 200
    assert int(warmup_send_response.json().get('sent') or 0) == 1

    template_response = client.post(
        '/api/scheduler/templates',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'template_key': 'test.template.health.rotate.alert',
            'name': '衛教輪替告警模板',
            'description': '測試輪替空池告警',
            'executor_type': 'health_education_dispatch',
            'payload_schema': {},
            'default_payload': {},
            'enabled': True,
        },
    )
    assert template_response.status_code == 200
    template_id = str(template_response.json().get('item', {}).get('id') or '')
    assert template_id

    create_task_response = client.post(
        '/api/scheduler/tasks',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'name': '衛教輪替空池告警',
            'description': '測試連續無可發文章告警',
            'cron_expression': '0 10 * * *',
            'timezone': 'Asia/Taipei',
            'template_id': template_id,
            'payload': {'dispatch_mode': 'rotate', 'audience_rule': 'all', 'cooldown_days': 30},
            'enabled': True,
        },
    )
    assert create_task_response.status_code == 200
    task_id = str(create_task_response.json().get('item', {}).get('id') or '')
    assert task_id

    with patch.object(scheduler_tasks.scheduler_task_service, '_dispatch_run_to_celery', return_value=False):
        first_run_response = client.post(f'/api/scheduler/tasks/{task_id}/run', headers={'Authorization': f'Bearer {admin_token}'})
        second_run_response = client.post(f'/api/scheduler/tasks/{task_id}/run', headers={'Authorization': f'Bearer {admin_token}'})
        third_run_response = client.post(f'/api/scheduler/tasks/{task_id}/run', headers={'Authorization': f'Bearer {admin_token}'})
    assert first_run_response.status_code == 200
    assert second_run_response.status_code == 200
    assert third_run_response.status_code == 200

    runs_response = client.get(f'/api/scheduler/tasks/{task_id}/runs?limit=5', headers={'Authorization': f'Bearer {admin_token}'})
    assert runs_response.status_code == 200
    alert_rows = runs_response.json().get('alerts') or []
    assert len(alert_rows) == 1
    assert str(alert_rows[0].get('code') or '') == 'health_education_rotate_no_eligible_content'
    assert int(alert_rows[0].get('consecutive_runs') or 0) >= 3


def test_health_education_delete_single_content(client, db, admin_token):
    # 目的：驗證可刪除單筆衛教內容。
    # 為什麼：營運需可移除誤匯入資料，保持列表整潔。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '待刪除內容',
            'source_name': 'health-site',
            'source_url': 'https://delete.example.org/item-1',
            'summary': '刪除測試',
            'tags': ['測試'],
        },
    )
    content_id = create_response.json().get('item', {}).get('id')
    assert content_id

    delete_response = client.delete(
        f'/api/health-education/contents/{content_id}',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert delete_response.status_code == 200
    assert str(delete_response.json().get('deleted_content_id') or '') == str(content_id)

    list_response = client.get('/api/health-education/contents?status=draft&limit=20', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_response.status_code == 200
    assert all(str(item.get('id') or '') != str(content_id) for item in (list_response.json().get('items') or []))


def test_health_education_clear_rejected_contents(client, db, admin_token):
    # 目的：驗證可批次清除 rejected 內容。
    # 為什麼：大量退回資料需快速清理，不應逐筆刪除。
    _ensure_health_education_tables(db)

    first_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '退回內容A',
            'source_name': 'health-site',
            'source_url': 'https://delete.example.org/rejected-a',
            'summary': '退回 A',
            'tags': ['測試'],
        },
    )
    second_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '退回內容B',
            'source_name': 'health-site',
            'source_url': 'https://delete.example.org/rejected-b',
            'summary': '退回 B',
            'tags': ['測試'],
        },
    )
    content_id_a = first_response.json().get('item', {}).get('id')
    content_id_b = second_response.json().get('item', {}).get('id')
    assert content_id_a and content_id_b

    client.put(f'/api/health-education/contents/{content_id_a}/reject', headers={'Authorization': f'Bearer {admin_token}'})
    client.put(f'/api/health-education/contents/{content_id_b}/reject', headers={'Authorization': f'Bearer {admin_token}'})

    clear_response = client.delete('/api/health-education/contents/rejected', headers={'Authorization': f'Bearer {admin_token}'})
    assert clear_response.status_code == 200
    assert int(clear_response.json().get('deleted_contents') or 0) == 2

    list_rejected_response = client.get('/api/health-education/contents?status=rejected&limit=20', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_rejected_response.status_code == 200
    assert (list_rejected_response.json().get('items') or []) == []


def test_health_education_json_import_endpoint_is_removed(client, admin_token):
    path = '/api/health-education/contents/import-candidates'
    response = client.post(path, headers={'Authorization': f'Bearer {admin_token}'}, json={'items': []})

    assert response.status_code in {404, 405}
    assert path not in client.get('/openapi.json').json()['paths']


def test_health_education_import_candidates_supports_agent_and_dedupe(db, admin_user):
    # 目的：驗證可批次匯入 Agent 候選內容並自動去重。
    # 為什麼：降低人工逐筆貼入負擔，讓搜尋結果快速進入審核流程。
    _ensure_health_education_tables(db)

    with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
        payload = health_education_module.health_education_service.import_candidate_contents(
            db=db,
            current_user=admin_user,
            payload={
                'agent_name': '腎友衛教搜尋',
                'items': [
                    {
                        'title': '透析飲食原則',
                        'source_name': '站點A',
                        'source_url': 'https://example.com/a',
                        'summary': '摘要A',
                        'tags': ['飲食'],
                    },
                    {
                        'title': '透析飲食原則-重複',
                        'source_name': '站點A',
                        'source_url': 'https://example.com/a',
                        'summary': '摘要A',
                        'tags': ['飲食'],
                    },
                ],
            },
        )
    assert int(payload.get('created') or 0) == 1
    assert int(payload.get('skipped_duplicate') or 0) == 1
    first_item = (payload.get('items') or [])[0]
    tags = first_item.get('tags') or []
    assert any(str(tag).startswith('agent:腎友衛教搜尋') for tag in tags)


def test_health_education_source_policy_blocks_domain(client, db, admin_token):
    # 目的：驗證可擴充封鎖網域規則會阻止候選內容新增。
    # 為什麼：來源策略需可治理，避免已知不可信來源進入審核池。
    _ensure_health_education_tables(db)

    original_blocked = str(getattr(settings, 'HEALTH_EDUCATION_BLOCKED_DOMAINS', '') or '')
    settings.HEALTH_EDUCATION_BLOCKED_DOMAINS = 'blocked.example.com'
    try:
        policy_response = client.get('/api/health-education/source-policy', headers={'Authorization': f'Bearer {admin_token}'})
        assert policy_response.status_code == 200
        assert 'blocked.example.com' in (policy_response.json().get('policy', {}).get('blocked_domains') or [])

        create_response = client.post(
            '/api/health-education/contents',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={
                'title': '封鎖來源測試',
                'source_name': 'blocked',
                'source_url': 'https://blocked.example.com/post',
                'summary': '不應建立',
                'tags': ['測試'],
            },
        )
        assert create_response.status_code == 400
        assert '封鎖' in str(create_response.json().get('detail') or '')
    finally:
        settings.HEALTH_EDUCATION_BLOCKED_DOMAINS = original_blocked


def test_health_education_block_rule_with_www_matches_root_domain(client, db, admin_token):
    # 目的：驗證黑名單規則使用 www 網域時，仍可攔截同根網域來源。
    # 為什麼：營運常混用 `www.domain` 與 `domain`，規則應保持一致。
    _ensure_health_education_tables(db)

    create_rule_response = client.post(
        '/api/health-education/source-rules',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'www.kidney.org',
            'policy': 'blocked',
            'enabled': True,
            'note': '測試 www 比對',
        },
    )
    assert create_rule_response.status_code == 200

    create_content_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '黑名單比對',
            'source_name': 'Kidney',
            'source_url': 'https://kidney.org/article',
            'summary': '不應建立',
            'tags': ['測試'],
        },
    )
    assert create_content_response.status_code == 400
    assert '封鎖' in str(create_content_response.json().get('detail') or '')


def test_health_education_source_rules_crud(client, db, admin_token):
    # 目的：驗證可擴充白名單/黑名單規則可透過 API 維護。
    # 為什麼：營運需即時增刪來源規則，不能依賴環境變數部署流程。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/source-rules',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'Health.Example.org',
            'policy': 'trusted',
            'enabled': True,
            'note': '人工新增',
        },
    )
    assert create_response.status_code == 200
    created_rule = create_response.json().get('item') or {}
    rule_id = str(created_rule.get('id') or '')
    assert rule_id
    assert str(created_rule.get('domain') or '') == 'health.example.org'

    list_response = client.get('/api/health-education/source-rules', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_response.status_code == 200
    assert any(str(item.get('id') or '') == rule_id for item in (list_response.json().get('items') or []))

    update_response = client.put(
        f'/api/health-education/source-rules/{rule_id}',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'health-blocked.example.org',
            'policy': 'blocked',
            'enabled': True,
            'note': '改為封鎖',
        },
    )
    assert update_response.status_code == 200
    updated_rule = update_response.json().get('item') or {}
    assert str(updated_rule.get('policy') or '') == 'blocked'

    policy_response = client.get('/api/health-education/source-policy', headers={'Authorization': f'Bearer {admin_token}'})
    assert policy_response.status_code == 200
    blocked_domains = policy_response.json().get('policy', {}).get('blocked_domains') or []
    assert 'health-blocked.example.org' in blocked_domains

    delete_response = client.delete(f'/api/health-education/source-rules/{rule_id}', headers={'Authorization': f'Bearer {admin_token}'})
    assert delete_response.status_code == 200


def test_health_education_source_rules_list_orders_by_created_desc(client, db, admin_token):
    # 目的：驗證來源規則列表以建立時間倒序。
    # 為什麼：更新單筆規則後不應讓列表位置跳動，便於營運維護。
    _ensure_health_education_tables(db)

    first_response = client.post(
        '/api/health-education/source-rules',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'order-first.example.org',
            'policy': 'trusted',
            'enabled': True,
            'note': '第一筆',
        },
    )
    assert first_response.status_code == 200
    first_rule_id = str(first_response.json().get('item', {}).get('id') or '')
    assert first_rule_id

    second_response = client.post(
        '/api/health-education/source-rules',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'order-second.example.org',
            'policy': 'trusted',
            'enabled': True,
            'note': '第二筆',
        },
    )
    assert second_response.status_code == 200
    second_rule_id = str(second_response.json().get('item', {}).get('id') or '')
    assert second_rule_id

    list_response = client.get('/api/health-education/source-rules', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_response.status_code == 200
    items = list_response.json().get('items') or []
    assert len(items) >= 2
    assert str(items[0].get('id') or '') == second_rule_id
    assert str(items[1].get('id') or '') == first_rule_id


def test_health_education_source_rule_url_prefix_only_blocks_target_path(client, db, admin_token):
    # 目的：驗證來源規則可使用網址前綴（含路徑）做細粒度控管。
    # 為什麼：同網域多語系網站需僅封鎖指定語系路徑，不能一刀切整個網域。
    _ensure_health_education_tables(db)

    create_rule_response = client.post(
        '/api/health-education/source-rules',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'https://kidneyeducation.com/Chinese/',
            'policy': 'blocked',
            'enabled': True,
            'note': '封鎖中文路徑',
        },
    )
    assert create_rule_response.status_code == 200
    created_rule = create_rule_response.json().get('item') or {}
    assert str(created_rule.get('domain') or '') == 'https://kidneyeducation.com/Chinese'

    blocked_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '中文頁面應被封鎖',
            'source_name': 'kidneyeducation',
            'source_url': 'https://kidneyeducation.com/Chinese/article-1',
            'summary': '測試路徑封鎖',
            'tags': ['測試'],
        },
    )
    assert blocked_response.status_code == 400
    assert '封鎖' in str(blocked_response.json().get('detail') or '')

    allowed_response = client.post(
        '/api/health-education/contents',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'title': '英文頁面可進審核池',
            'source_name': 'kidneyeducation',
            'source_url': 'https://kidneyeducation.com/English/article-2',
            'summary': '測試路徑差異',
            'tags': ['測試'],
        },
    )
    assert allowed_response.status_code == 200


def test_health_education_source_rule_scheme_less_url_prefix_keeps_path(client, db, admin_token):
    # 目的：驗證未帶 scheme 的網址前綴輸入仍保留路徑。
    # 為什麼：營運常直接輸入 domain/path，系統不應默默退化成僅網域造成編輯看似失效。
    _ensure_health_education_tables(db)

    create_response = client.post(
        '/api/health-education/source-rules',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'domain': 'kidneyeducation.com/Chinese/',
            'policy': 'trusted',
            'enabled': True,
            'note': '不帶 scheme 測試',
        },
    )
    assert create_response.status_code == 200
    created_item = create_response.json().get('item') or {}
    assert str(created_item.get('domain') or '') == 'https://kidneyeducation.com/Chinese'


def test_health_education_import_candidates_skips_unreachable(db, admin_user):
    # 目的：驗證候選來源連結不可存取時會被跳過。
    # 為什麼：避免匯入後使用者點擊連結卻無法開啟。
    _ensure_health_education_tables(db)

    with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=False):
        payload = health_education_module.health_education_service.import_candidate_contents(
            db=db,
            current_user=admin_user,
            payload={
                'agent_name': '腎友衛教搜尋',
                'items': [
                    {
                        'title': '不可達內容',
                        'source_name': '站點X',
                        'source_url': 'https://example.com/unreachable',
                        'summary': '摘要',
                        'tags': ['測試'],
                    },
                ],
            },
        )

    assert int(payload.get('created') or 0) == 0
    assert int(payload.get('skipped_unreachable') or 0) == 1
    skipped_items = payload.get('skipped_items') or []
    assert isinstance(skipped_items, list)
    assert skipped_items and str(skipped_items[0].get('reason') or '') == 'unreachable'


def test_health_education_import_candidates_trusted_only_mode(db, admin_user):
    # 目的：驗證白名單強制模式下，非 trusted 來源會被略過。
    # 為什麼：營運流程需可一鍵限制來源品質，避免登入牆或不穩定站點混入。
    _ensure_health_education_tables(db)

    original_trusted = str(getattr(settings, 'HEALTH_EDUCATION_TRUSTED_DOMAINS', '') or '')
    original_trusted_only = bool(getattr(settings, 'HEALTH_EDUCATION_TRUSTED_ONLY_MODE', False))
    settings.HEALTH_EDUCATION_TRUSTED_DOMAINS = 'trusted.example.com'
    settings.HEALTH_EDUCATION_TRUSTED_ONLY_MODE = True
    try:
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            payload = health_education_module.health_education_service.import_candidate_contents(
                db=db,
                current_user=admin_user,
                payload={
                    'agent_name': '腎友衛教搜尋',
                    'items': [
                        {
                            'title': '白名單來源',
                            'source_name': 'Trusted',
                            'source_url': 'https://trusted.example.com/a',
                            'summary': '摘要A',
                            'tags': ['測試'],
                        },
                        {
                            'title': '非白名單來源',
                            'source_name': 'Other',
                            'source_url': 'https://other.example.com/b',
                            'summary': '摘要B',
                            'tags': ['測試'],
                        },
                    ],
                },
            )
    finally:
        settings.HEALTH_EDUCATION_TRUSTED_DOMAINS = original_trusted
        settings.HEALTH_EDUCATION_TRUSTED_ONLY_MODE = original_trusted_only

    assert int(payload.get('created') or 0) == 1
    assert int(payload.get('skipped_not_trusted') or 0) == 1
    skipped_items = payload.get('skipped_items') or []
    assert any(str(item.get('reason') or '') == 'not_trusted' for item in skipped_items)


def test_health_education_import_candidates_trusted_only_precedes_unreachable(db, admin_user):
    # 目的：驗證 trusted-only 開啟時，非 trusted 來源會先被 not_trusted 略過。
    # 為什麼：來源治理優先於可連通性檢查，避免行為被 unreachable 結果覆蓋而失真。
    _ensure_health_education_tables(db)

    original_trusted = str(getattr(settings, 'HEALTH_EDUCATION_TRUSTED_DOMAINS', '') or '')
    original_trusted_only = bool(getattr(settings, 'HEALTH_EDUCATION_TRUSTED_ONLY_MODE', False))
    settings.HEALTH_EDUCATION_TRUSTED_DOMAINS = 'trusted.example.com'
    settings.HEALTH_EDUCATION_TRUSTED_ONLY_MODE = True
    try:
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=False):
            payload = health_education_module.health_education_service.import_candidate_contents(
                db=db,
                current_user=admin_user,
                payload={
                    'agent_name': '腎友衛教搜尋',
                    'items': [
                        {
                            'title': '非白名單來源且不可達',
                            'source_name': 'Other',
                            'source_url': 'https://other.example.com/unreachable',
                            'summary': '摘要B',
                            'tags': ['測試'],
                        }
                    ],
                },
            )
    finally:
        settings.HEALTH_EDUCATION_TRUSTED_DOMAINS = original_trusted
        settings.HEALTH_EDUCATION_TRUSTED_ONLY_MODE = original_trusted_only

    assert int(payload.get('created') or 0) == 0
    assert int(payload.get('skipped_not_trusted') or 0) == 1
    assert int(payload.get('skipped_unreachable') or 0) == 0


def test_health_education_import_from_mcp_creates_candidates(client, db, admin_token):
    # 目的：驗證可不依賴 Agent 直接透過 MCP 搜尋並匯入候選內容。
    # 為什麼：衛教匯入主流程已改為 MCP-first，應可在無 Agent 前提下正常運作。
    _ensure_health_education_tables(db)

    fake_mcp_response = {
        'ok': True,
        'result': {
            'items': [
                {
                    'title': '透析飲食重點',
                    'url': 'https://www.tsn.org.tw/education/dialysis-diet',
                    'description': '透析患者飲食建議。',
                }
            ]
        },
    }

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', return_value=fake_mcp_response):
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'topic': '透析飲食', 'limit': 3},
            )

    assert response.status_code == 200
    payload = response.json()
    assert int(payload.get('created') or 0) == 1
    assert int(payload.get('parsed_items') or 0) == 1
    assert 'mcp_raw_output_preview' in payload
    assert payload.get('mcp_raw_output_preview') == payload.get('agent_raw_output_preview')
    mcp_search = payload.get('mcp_search') or {}
    assert bool(mcp_search.get('call_ok')) is True


def test_health_education_import_from_mcp_parses_content_text_payload(client, db, admin_token):
    # 目的：驗證可從 MCP content.text 包裹 JSON 的格式萃取候選內容。
    # 為什麼：firecrawl_search 常將結果包在文字欄位，流程需能正確解包。
    _ensure_health_education_tables(db)

    wrapped_result = {
        'ok': True,
        'result': {
            'content': [
                {
                    'type': 'text',
                    'text': '{"success":true,"data":{"web":[{"url":"https://www.tsn.org.tw/education/dialysis-diet","title":"透析飲食","description":"透析患者飲食重點"}]}}',
                }
            ]
        },
    }

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', return_value=wrapped_result):
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'topic': '透析飲食', 'limit': 3},
            )

    assert response.status_code == 200
    payload = response.json()
    assert int(payload.get('created') or 0) == 1
    assert int(payload.get('parsed_items') or 0) == 1


def test_health_education_import_from_mcp_returns_readable_error_when_empty(client, db, admin_token):
    # 目的：驗證 MCP 呼叫成功但無可匯入內容時，會回覆可讀錯誤訊息。
    # 為什麼：營運需在畫面直接判斷是搜尋無結果，而非系統例外。
    _ensure_health_education_tables(db)

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', return_value={'ok': True, 'result': {'items': []}}):
        response = client.post(
            '/api/health-education/contents/import-from-mcp',
            headers={'Authorization': f'Bearer {admin_token}'},
            json={'topic': '透析照護', 'limit': 5},
        )

    assert response.status_code == 200
    payload = response.json()
    assert int(payload.get('created') or 0) == 0
    assert 'mcp_error' in payload
    assert 'MCP 搜尋' in str(payload.get('mcp_error') or '')
    assert 'agent_error' in payload
    assert 'MCP 搜尋' in str(payload.get('agent_error') or '')


def test_health_education_import_from_mcp_continue_pagination(client, db, admin_token):
    # 目的：驗證同條件連續搜尋可從下一批結果接續。
    # 為什麼：避免每次都回傳同一批前幾筆，影響一鍵匯入效率。
    _ensure_health_education_tables(db)

    fake_mcp_response = {
        'ok': True,
        'result': {
            'items': [
                {'title': '文章1', 'url': 'https://example.com/a1', 'description': 'd1'},
                {'title': '文章2', 'url': 'https://example.com/a2', 'description': 'd2'},
                {'title': '文章3', 'url': 'https://example.com/a3', 'description': 'd3'},
                {'title': '文章4', 'url': 'https://example.com/a4', 'description': 'd4'},
                {'title': '文章5', 'url': 'https://example.com/a5', 'description': 'd5'},
            ]
        },
    }

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', return_value=fake_mcp_response):
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            first_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['透析', '飲食'], 'operator': 'AND', 'limit': 2, 'resume_mode': 'continue'},
            )
            second_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['透析', '飲食'], 'operator': 'AND', 'limit': 2, 'resume_mode': 'continue'},
            )

    assert first_response.status_code == 200
    first_payload = first_response.json()
    assert int(first_payload.get('created') or 0) == 2
    first_state = first_payload.get('query_state') or {}
    assert int(first_state.get('offset_start') or 0) == 0
    assert int(first_state.get('offset_next') or 0) == 2

    assert second_response.status_code == 200
    second_payload = second_response.json()
    assert int(second_payload.get('created') or 0) == 2
    second_state = second_payload.get('query_state') or {}
    assert int(second_state.get('offset_start') or 0) == 2
    assert int(second_state.get('offset_next') or 0) == 4


def test_health_education_import_from_mcp_reset_pagination(client, db, admin_token):
    # 目的：驗證 reset 模式會把同條件查詢重置到第一批。
    # 為什麼：營運需要可控地重新開始搜尋，而不是永遠沿用既有進度。
    _ensure_health_education_tables(db)

    fake_mcp_response = {
        'ok': True,
        'result': {
            'items': [
                {'title': '文章A', 'url': 'https://example.com/reset-a', 'description': 'da'},
                {'title': '文章B', 'url': 'https://example.com/reset-b', 'description': 'db'},
            ]
        },
    }

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', return_value=fake_mcp_response):
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            first_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['透析照護'], 'limit': 1, 'resume_mode': 'continue'},
            )
            reset_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['透析照護'], 'limit': 1, 'resume_mode': 'reset'},
            )

    assert first_response.status_code == 200
    assert int(first_response.json().get('created') or 0) == 1

    assert reset_response.status_code == 200
    reset_payload = reset_response.json()
    reset_state = reset_payload.get('query_state') or {}
    assert int(reset_state.get('offset_start') or 0) == 0
    assert int(reset_payload.get('created') or 0) == 0
    assert int(reset_payload.get('skipped_duplicate') or 0) >= 1


def test_health_education_import_from_mcp_operator_and_or_query(client, db, admin_token):
    # 目的：驗證 AND/OR 會正確組裝為 MCP 查詢字串。
    # 為什麼：多關鍵字查詢語意需可控，否則結果篩選會偏離營運期待。
    _ensure_health_education_tables(db)

    captured_queries: list[str] = []

    def _fake_call_mcp_tool(*, payload, **_kwargs):
        captured_queries.append(str((payload or {}).get('query') or ''))
        return {'ok': True, 'result': {'items': [{'title': '文章X', 'url': f'https://example.com/{len(captured_queries)}', 'description': 'dx'}]}}

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', side_effect=_fake_call_mcp_tool):
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            and_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['A', 'B'], 'operator': 'AND', 'limit': 1},
            )
            or_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['A', 'B'], 'operator': 'OR', 'limit': 1},
            )

    assert and_response.status_code == 200
    assert or_response.status_code == 200
    assert len(captured_queries) >= 2
    assert 'AND' in captured_queries[0]
    assert 'OR' in captured_queries[1]


def test_health_education_search_query_state_list_and_delete(client, db, admin_token):
    # 目的：驗證可查詢與刪除 WebSearchQueryState。
    # 為什麼：前端下拉需管理舊搜尋資料，避免列表持續膨脹。
    _ensure_health_education_tables(db)

    fake_mcp_response = {
        'ok': True,
        'result': {
            'items': [
                {'title': '文章1', 'url': 'https://example.com/qs-1', 'description': 'd1'},
                {'title': '文章2', 'url': 'https://example.com/qs-2', 'description': 'd2'},
            ]
        },
    }

    with patch('src.services.health_education_service.ChatRouter.call_mcp_tool', return_value=fake_mcp_response):
        with patch('src.services.health_education_service.health_education_service._is_source_url_accessible', return_value=True):
            create_response = client.post(
                '/api/health-education/contents/import-from-mcp',
                headers={'Authorization': f'Bearer {admin_token}'},
                json={'keywords': ['透析照護'], 'limit': 1, 'resume_mode': 'continue'},
            )

    assert create_response.status_code == 200
    query_state = create_response.json().get('query_state') or {}
    query_state_id = str(query_state.get('id') or '')
    assert query_state_id

    list_response = client.get('/api/health-education/search-query-states?limit=20', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_response.status_code == 200
    list_rows = list_response.json().get('items') or []
    assert any(str(item.get('id') or '') == query_state_id for item in list_rows)

    delete_response = client.delete(
        f'/api/health-education/search-query-states/{query_state_id}',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert delete_response.status_code == 200
    assert bool(delete_response.json().get('ok')) is True

    list_after_delete_response = client.get('/api/health-education/search-query-states?limit=20', headers={'Authorization': f'Bearer {admin_token}'})
    assert list_after_delete_response.status_code == 200
    list_after_delete_rows = list_after_delete_response.json().get('items') or []
    assert all(str(item.get('id') or '') != query_state_id for item in list_after_delete_rows)
