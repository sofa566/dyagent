from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Body, Depends
from sqlalchemy.orm import Session

from src.api.errors import forbidden_error
from src.core.database import get_db
from src.middleware.auth import get_current_user
from src.middleware.rbac import check_permission
from src.models import User
from src.services.graphrag.graph_ingest_service import graph_ingest_service
from src.services.health_education_service import health_education_service

router = APIRouter()


def _require_health_education_permission(*, current_user: User, db: Session, permission_keys: list[str]) -> None:
    # 目的：檢查衛教提醒模組授權。
    # 為什麼：避免腎友照護舊權限橫向取得衛教提醒操作權限，需嚴格依新權限鍵檢查。
    normalized_permission_keys = [str(permission_key or '').strip() for permission_key in permission_keys if str(permission_key or '').strip()]
    can_manage = bool(any(check_permission(current_user, permission_key, db=db) for permission_key in normalized_permission_keys))
    if not can_manage:
        raise forbidden_error('無權限操作衛教內容管理')


@router.post('/health-education/contents')
async def create_health_education_content(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.create'])
    return health_education_service.create_content(db=db, payload=payload, current_user=current_user)


@router.get('/health-education/contents')
async def list_health_education_contents(
    status: str = '',
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.read'])
    return health_education_service.list_contents(db=db, status=status, page=page, page_size=page_size)


@router.post('/health-education/contents/import-candidates')
async def import_health_education_candidates(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.import.manual'])
    return health_education_service.import_candidate_contents(db=db, payload=payload, current_user=current_user)


@router.post('/health-education/contents/import-from-mcp')
async def import_health_education_candidates_from_mcp(
    payload: dict = Body(default={}),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.import.mcp'])
    return health_education_service.import_candidates_from_mcp(db=db, payload=payload, current_user=current_user)


@router.get('/health-education/source-policy')
async def get_health_education_source_policy(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.source_rule.read'])
    return health_education_service.get_source_policy(db=db)


@router.get('/health-education/search-query-states')
async def list_health_education_search_query_states(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.read', 'health_education.import.mcp'])
    return health_education_service.list_web_search_query_states(db=db, current_user=current_user, limit=limit)


@router.delete('/health-education/search-query-states/{query_state_id}')
async def delete_health_education_search_query_state(
    query_state_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.import.mcp'])
    return health_education_service.delete_web_search_query_state(db=db, current_user=current_user, query_state_id=query_state_id)


@router.get('/health-education/source-rules')
async def list_health_education_source_rules(
    enabled_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.source_rule.read'])
    return health_education_service.list_source_rules(db=db, enabled_only=enabled_only)


@router.post('/health-education/source-rules')
async def create_health_education_source_rule(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.source_rule.create'])
    return health_education_service.create_source_rule(db=db, payload=payload, current_user=current_user)


@router.put('/health-education/source-rules/{rule_id}')
async def update_health_education_source_rule(
    rule_id: str,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.source_rule.update'])
    return health_education_service.update_source_rule(db=db, rule_id=rule_id, payload=payload, current_user=current_user)


@router.delete('/health-education/source-rules/{rule_id}')
async def delete_health_education_source_rule(
    rule_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.source_rule.delete'])
    return health_education_service.delete_source_rule(db=db, rule_id=rule_id)


@router.put('/health-education/contents/{content_id}/approve')
async def approve_health_education_content(
    content_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.approve'])
    response_payload = health_education_service.approve_content(db=db, content_id=content_id, current_user=current_user)
    graph_ingest_payload = response_payload.get('graph_ingest') if isinstance(response_payload, dict) else {}
    job_payload = graph_ingest_payload.get('job') if isinstance(graph_ingest_payload, dict) else {}
    queued_job_id = str((job_payload or {}).get('id') or '').strip()
    if queued_job_id:
        background_tasks.add_task(graph_ingest_service.execute_ingest_job, job_id=queued_job_id)
    return response_payload


@router.put('/health-education/contents/{content_id}/reject')
async def reject_health_education_content(
    content_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.reject'])
    return health_education_service.reject_content(db=db, content_id=content_id, current_user=current_user)


@router.post('/health-education/contents/{content_id}/send-now')
async def send_health_education_content_now(
    content_id: str,
    payload: dict = Body(default={}),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.send'])
    audience_rule = str((payload or {}).get('audience_rule') or 'all').strip().lower() or 'all'
    return await health_education_service.send_content_now(
        db=db,
        content_id=content_id,
        audience_rule=audience_rule,
        trigger_source='manual',
    )


@router.post('/health-education/contents/{content_id}/schedule')
async def schedule_health_education_content(
    content_id: str,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.schedule'])
    return health_education_service.schedule_content(db=db, content_id=content_id, payload=payload, current_user=current_user)


@router.get('/health-education/contents/{content_id}/logs')
async def list_health_education_delivery_logs(
    content_id: str,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.log.read'])
    return health_education_service.list_delivery_logs(db=db, content_id=content_id, limit=limit)


@router.get('/health-education/graph-ingest-jobs')
async def list_health_education_graph_ingest_jobs(
    content_id: str = '',
    status: str = '',
    approved_only: bool = True,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.read'])
    return health_education_service.list_graph_ingest_jobs(
        db=db,
        content_id=content_id,
        status=status,
        approved_only=approved_only,
        limit=limit,
    )


@router.post('/health-education/graph-ingest-jobs/{job_id}/rerun')
async def rerun_health_education_graph_ingest_job(
    job_id: str,
    payload: dict = Body(default={}),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.approve'])
    rerun_payload = payload if isinstance(payload, dict) else {}
    return graph_ingest_service.rerun_ingest_job_with_payload(db=db, job_id=job_id, payload=rerun_payload)


@router.get('/health-education/graph-ingest-jobs/{job_id}/cypher-plan')
async def get_health_education_graph_ingest_job_cypher_plan(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.read'])
    return graph_ingest_service.get_ingest_job_cypher_plan(db=db, job_id=job_id)


@router.post('/health-education/graph-ingest-jobs/{job_id}/rollback')
async def rollback_health_education_graph_ingest_job(
    job_id: str,
    payload: dict = Body(default={}),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.approve'])
    rollback_payload = payload if isinstance(payload, dict) else {}
    return graph_ingest_service.rollback_ingest_job_with_payload(db=db, job_id=job_id, payload=rollback_payload)


@router.post('/health-education/graph-ingest-jobs/{job_id}/execute-cypher')
async def execute_health_education_graph_ingest_job_cypher(
    job_id: str,
    action: str = Body(default='query', embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.approve'])
    return graph_ingest_service.execute_ingest_job_cypher(db=db, job_id=job_id, action=action)


@router.delete('/health-education/contents/rejected')
async def clear_rejected_health_education_contents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.delete'])
    return health_education_service.clear_rejected_contents(db=db)


@router.delete('/health-education/contents/{content_id}')
async def delete_health_education_content(
    content_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_health_education_permission(current_user=current_user, db=db, permission_keys=['health_education.content.delete'])
    return health_education_service.delete_content(db=db, content_id=content_id)
