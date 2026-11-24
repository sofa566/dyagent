from __future__ import annotations

import json

from sqlalchemy.orm import Session

from src.api.errors import not_found_error, validation_error
from src.core.config import settings
from src.core.database import SessionLocal
from src.core.logging import get_logger
from src.models import GraphIngestJob, HealthEducationContent
from src.services.graphrag.neo4j_client import neo4j_graph_client
from src.services.graphrag.prompt_loader import load_backend_prompt
from src.services.graphrag.schema_catalog import (
    get_allowed_node_labels,
    get_allowed_relation_types,
    render_ingest_allowed_label_lines,
    render_ingest_allowed_relation_types,
)
from src.services.llm_client import LLMClient

logger = get_logger(__name__)

ALLOWED_NODE_LABELS = get_allowed_node_labels()
ALLOWED_RELATION_TYPES = get_allowed_relation_types()


class GraphIngestService:
    # 目的：處理 approved 衛教內容的圖譜入庫流程。
    # 為什麼：需先抽取、驗證、去重後再以安全 Cypher 寫入，避免圖譜污染。

    def __init__(self) -> None:
        self._llm_client = LLMClient()
        prompt_template = load_backend_prompt(relative_path='prompts/graphrag/graph_ingest_extract_prompt_template.txt')
        self._extract_prompt_template = (
            prompt_template
            .replace('{{ALLOWED_LABEL_LINES}}', render_ingest_allowed_label_lines())
            .replace('{{ALLOWED_RELATION_TYPES}}', render_ingest_allowed_relation_types())
        )

    def enqueue_approved_health_education(self, *, db: Session, content: HealthEducationContent) -> dict:
        # 目的：建立 approved 內容的待處理圖譜任務。
        # 為什麼：讓核准 API 先秒回，再由背景程序處理耗時的 LLM/Neo4j 寫入。
        job = self._create_ingest_job(db=db, content=content)
        return {'ok': True, 'queued': True, 'job': self._serialize_job(job=job)}

    def ingest_approved_health_education(self, *, db: Session, content: HealthEducationContent) -> dict:
        # 目的：執行 approved 衛教內容的完整 ingest pipeline。
        # 為什麼：Phase 4 要求在 approve 後自動觸發，並保留可追溯任務狀態。
        job = self._create_ingest_job(db=db, content=content)
        return self._run_ingest_pipeline(db=db, content=content, job=job)

    def execute_ingest_job(self, *, job_id: str) -> None:
        # 目的：在背景程序執行指定圖譜任務。
        # 為什麼：approve API 只負責排入佇列，耗時流程由背景執行避免前端等待。
        db = SessionLocal()
        try:
            normalized_job_id = str(job_id or '').strip()
            if not normalized_job_id:
                return
            job = db.query(GraphIngestJob).filter(GraphIngestJob.id == normalized_job_id).first()
            if job is None:
                logger.warning('graph_ingest.job_not_found', job_id=normalized_job_id)
                return
            content_row = db.query(HealthEducationContent).filter(HealthEducationContent.id == str(job.source_id or '')).first()
            if content_row is None:
                job.status = 'failed'
                job.error_code = 'source_content_not_found'
                job.error_message = f'找不到 source_id={str(job.source_id or "")}'[:500]
                db.add(job)
                db.commit()
                return
            self._run_ingest_pipeline(db=db, content=content_row, job=job)
        except Exception as error:
            logger.warning('graph_ingest.background_unexpected_failure', job_id=str(job_id or ''), error=str(error)[:500])
            db.rollback()
        finally:
            db.close()

    def rerun_ingest_job_with_payload(self, *, db: Session, job_id: str, payload: dict) -> dict:
        # 目的：用人工調整後 payload 重新執行指定 ingest job。
        # 為什麼：review_required/failed 任務需可在不重新 approve 的情況下快速修復與重跑。
        normalized_job_id = str(job_id or '').strip()
        if not normalized_job_id:
            raise validation_error('job_id 不可為空')
        if not isinstance(payload, dict):
            raise validation_error('payload 需為 JSON 物件')

        job = db.query(GraphIngestJob).filter(GraphIngestJob.id == normalized_job_id).first()
        if job is None:
            raise not_found_error('GraphIngestJob', normalized_job_id)

        content_row = db.query(HealthEducationContent).filter(HealthEducationContent.id == str(job.source_id or '')).first()
        if content_row is None:
            raise validation_error('找不到對應衛教內容，無法重跑')

        try:
            validated_payload = self._validate_and_deduplicate_payload(extracted_payload=payload)
            query_tasks = self._build_safe_query_cypher(validated_payload=validated_payload)
            cypher_tasks = self._build_safe_merge_cypher(validated_payload=validated_payload)
            rollback_tasks = self._build_safe_rollback_cypher(validated_payload=validated_payload)
            self._execute_cypher_tasks(cypher_tasks=cypher_tasks)
            job.status = 'success'
            job.error_code = None
            job.error_message = None
            job.extracted_payload = payload
            job.validated_payload = validated_payload
            job.cypher_statements = [task['query'] for task in cypher_tasks]
            db.add(job)
            db.commit()
            db.refresh(job)
            return {
                'ok': True,
                'job': self._serialize_job(job=job),
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=query_tasks),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=cypher_tasks),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=rollback_tasks),
                },
            }
        except GraphIngestReviewRequiredError as error:
            job.status = 'review_required'
            job.error_code = str(error.error_code or 'review_required')
            job.error_message = str(error.error_message or '')[:500]
            job.extracted_payload = payload
            if error.validated_payload is not None:
                job.validated_payload = error.validated_payload
            db.add(job)
            db.commit()
            db.refresh(job)
            return {'ok': False, 'job': self._serialize_job(job=job), 'cypher_plan': {'query': [], 'upsert': [], 'rollback': []}}
        except Exception as error:
            logger.warning('graph_ingest.rerun_unexpected_failure', job_id=normalized_job_id, error=str(error)[:500])
            job.status = 'failed'
            job.error_code = 'graph_ingest_unexpected_failure'
            job.error_message = str(error)[:500]
            job.extracted_payload = payload
            db.add(job)
            db.commit()
            db.refresh(job)
            return {'ok': False, 'job': self._serialize_job(job=job), 'cypher_plan': {'query': [], 'upsert': [], 'rollback': []}}

    def get_ingest_job_cypher_plan(self, *, db: Session, job_id: str) -> dict:
        # 目的：取得指定 job 的新增/還原 Cypher 計畫。
        # 為什麼：前端需可視化「再做」與「還原」將執行的語句，降低除錯成本。
        normalized_job_id = str(job_id or '').strip()
        if not normalized_job_id:
            raise validation_error('job_id 不可為空')
        job = db.query(GraphIngestJob).filter(GraphIngestJob.id == normalized_job_id).first()
        if job is None:
            raise not_found_error('GraphIngestJob', normalized_job_id)
        payload = self._pick_job_payload(job=job)
        try:
            validated_payload = self._validate_and_deduplicate_payload(extracted_payload=payload)
            query_tasks = self._build_safe_query_cypher(validated_payload=validated_payload)
            upsert_tasks = self._build_safe_merge_cypher(validated_payload=validated_payload)
            rollback_tasks = self._build_safe_rollback_cypher(validated_payload=validated_payload)
            return {
                'ok': True,
                'job': self._serialize_job(job=job),
                'payload': payload,
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=query_tasks),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=upsert_tasks),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=rollback_tasks),
                },
            }
        except GraphIngestReviewRequiredError as error:
            return {
                'ok': False,
                'job': self._serialize_job(job=job),
                'payload': payload,
                'error_code': str(error.error_code or 'review_required'),
                'error_message': str(error.error_message or ''),
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=[]),
                },
            }
        except Exception as error:
            logger.warning('graph_ingest.cypher_plan_unexpected_failure', job_id=normalized_job_id, error=str(error)[:500])
            return {
                'ok': False,
                'job': self._serialize_job(job=job),
                'payload': payload,
                'error_code': 'graph_ingest_unexpected_failure',
                'error_message': str(error)[:500],
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=[]),
                },
            }

    def rollback_ingest_job_with_payload(self, *, db: Session, job_id: str, payload: dict) -> dict:
        # 目的：依指定 payload 執行還原 Cypher（刪除新增關係與孤立節點）。
        # 為什麼：需要把圖譜狀態回復到該次新增前，支援人工修正與重跑。
        normalized_job_id = str(job_id or '').strip()
        if not normalized_job_id:
            raise validation_error('job_id 不可為空')
        if not isinstance(payload, dict):
            raise validation_error('payload 需為 JSON 物件')
        job = db.query(GraphIngestJob).filter(GraphIngestJob.id == normalized_job_id).first()
        if job is None:
            raise not_found_error('GraphIngestJob', normalized_job_id)
        try:
            validated_payload = self._validate_and_deduplicate_payload(extracted_payload=payload)
            query_tasks = self._build_safe_query_cypher(validated_payload=validated_payload)
            rollback_tasks = self._build_safe_rollback_cypher(validated_payload=validated_payload)
            self._execute_cypher_tasks(cypher_tasks=rollback_tasks)
            return {
                'ok': True,
                'job': self._serialize_job(job=job),
                'payload': payload,
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=query_tasks),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=rollback_tasks),
                },
            }
        except GraphIngestReviewRequiredError as error:
            return {
                'ok': False,
                'job': self._serialize_job(job=job),
                'payload': payload,
                'error_code': str(error.error_code or 'review_required'),
                'error_message': str(error.error_message or ''),
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=[]),
                },
            }
        except Exception as error:
            logger.warning('graph_ingest.rollback_unexpected_failure', job_id=normalized_job_id, error=str(error)[:500])
            return {
                'ok': False,
                'job': self._serialize_job(job=job),
                'payload': payload,
                'error_code': 'graph_ingest_unexpected_failure',
                'error_message': str(error)[:500],
                'cypher_plan': {
                    'query': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'upsert': self._serialize_cypher_tasks(cypher_tasks=[]),
                    'rollback': self._serialize_cypher_tasks(cypher_tasks=[]),
                },
            }

    def execute_ingest_job_cypher(self, *, db: Session, job_id: str, action: str) -> dict:
        # 目的：執行指定 job 的查詢/新增/還原 Cypher 計畫。
        # 為什麼：前端需要逐框手動執行，並即時看到每次執行結果。
        normalized_job_id = str(job_id or '').strip()
        normalized_action = str(action or '').strip().lower()
        if not normalized_job_id:
            raise validation_error('job_id 不可為空')
        if normalized_action not in {'query', 'upsert', 'rollback'}:
            raise validation_error('action 只允許 query / upsert / rollback')

        job = db.query(GraphIngestJob).filter(GraphIngestJob.id == normalized_job_id).first()
        if job is None:
            raise not_found_error('GraphIngestJob', normalized_job_id)

        payload = self._pick_job_payload(job=job)
        try:
            validated_payload = self._validate_and_deduplicate_payload(extracted_payload=payload)
            query_tasks = self._build_safe_query_cypher(validated_payload=validated_payload)
            upsert_tasks = self._build_safe_merge_cypher(validated_payload=validated_payload)
            rollback_tasks = self._build_safe_rollback_cypher(validated_payload=validated_payload)
            cypher_plan = {
                'query': self._serialize_cypher_tasks(cypher_tasks=query_tasks),
                'upsert': self._serialize_cypher_tasks(cypher_tasks=upsert_tasks),
                'rollback': self._serialize_cypher_tasks(cypher_tasks=rollback_tasks),
            }
            action_task_map = {
                'query': query_tasks,
                'upsert': upsert_tasks,
                'rollback': rollback_tasks,
            }
            selected_tasks = action_task_map[normalized_action]
            execution_result = self._execute_selected_cypher_tasks(action=normalized_action, cypher_tasks=selected_tasks)
            return {
                'ok': True,
                'job': self._serialize_job(job=job),
                'action': normalized_action,
                'payload': payload,
                'cypher_plan': cypher_plan,
                'execution_result': execution_result,
            }
        except GraphIngestReviewRequiredError as error:
            return {
                'ok': False,
                'job': self._serialize_job(job=job),
                'action': normalized_action,
                'payload': payload,
                'error_code': str(error.error_code or 'review_required'),
                'error_message': str(error.error_message or ''),
                'cypher_plan': {'query': [], 'upsert': [], 'rollback': []},
                'execution_result': {'action': normalized_action, 'executed': 0, 'elapsed_ms': 0, 'details': []},
            }
        except Exception as error:
            logger.warning('graph_ingest.execute_cypher_unexpected_failure', job_id=normalized_job_id, action=normalized_action, error=str(error)[:500])
            return {
                'ok': False,
                'job': self._serialize_job(job=job),
                'action': normalized_action,
                'payload': payload,
                'error_code': 'graph_ingest_unexpected_failure',
                'error_message': str(error)[:500],
                'cypher_plan': {'query': [], 'upsert': [], 'rollback': []},
                'execution_result': {'action': normalized_action, 'executed': 0, 'elapsed_ms': 0, 'details': []},
            }

    def _build_safe_query_cypher(self, *, validated_payload: dict) -> list[dict]:
        # 目的：產生人工檢視用的查詢 Cypher。
        # 為什麼：前端需要可直接複製查詢語句，快速確認節點與關係是否存在。
        query_tasks: list[dict] = []
        for node_row in list(validated_payload.get('nodes') or []):
            node_label = str(node_row.get('label') or '').strip()
            node_name = str(node_row.get('name') or '').strip()
            if (not node_label) or (not node_name):
                continue
            query_tasks.append(
                {
                    'query': f'MATCH (n:{node_label} {{name: $name}}) RETURN n LIMIT 25',
                    'params': {'name': node_name},
                }
            )

        for relation_row in list(validated_payload.get('relations') or []):
            from_node = self._find_node_by_id(validated_payload=validated_payload, node_id=str(relation_row.get('from_id') or ''))
            to_node = self._find_node_by_id(validated_payload=validated_payload, node_id=str(relation_row.get('to_id') or ''))
            relation_type = str(relation_row.get('type') or '').strip()
            if from_node is None or to_node is None or (not relation_type):
                continue
            query_tasks.append(
                {
                    'query': (
                        f'MATCH (a:{str(from_node.get("label") or "")} {{name: $from_name}}) '
                        f'MATCH (b:{str(to_node.get("label") or "")} {{name: $to_name}}) '
                        f'OPTIONAL MATCH (a)-[r:{relation_type}]->(b) '
                        'RETURN a, r, b LIMIT 25'
                    ),
                    'params': {
                        'from_name': str(from_node.get('name') or ''),
                        'to_name': str(to_node.get('name') or ''),
                    },
                }
            )
        return query_tasks

    def _pick_job_payload(self, *, job: GraphIngestJob) -> dict:
        validated_payload = job.validated_payload if isinstance(job.validated_payload, dict) else {}
        extracted_payload = job.extracted_payload if isinstance(job.extracted_payload, dict) else {}
        validated_nodes = validated_payload.get('nodes') if isinstance(validated_payload.get('nodes'), list) else []
        extracted_nodes = extracted_payload.get('nodes') if isinstance(extracted_payload.get('nodes'), list) else []
        if validated_nodes:
            return validated_payload
        if extracted_nodes:
            return extracted_payload
        return validated_payload if validated_payload else extracted_payload

    def _build_safe_rollback_cypher(self, *, validated_payload: dict) -> list[dict]:
        # 目的：產生回復到新增前狀態的安全 Cypher。
        # 為什麼：人工修正前需可移除既有新增內容，避免關係與節點殘留。
        rollback_tasks: list[dict] = []
        for relation_row in list(validated_payload.get('relations') or []):
            from_node = self._find_node_by_id(validated_payload=validated_payload, node_id=str(relation_row.get('from_id') or ''))
            to_node = self._find_node_by_id(validated_payload=validated_payload, node_id=str(relation_row.get('to_id') or ''))
            if from_node is None or to_node is None:
                continue
            relation_type = str(relation_row.get('type') or '').strip()
            if not relation_type:
                continue
            rollback_tasks.append(
                {
                    'query': (
                        f'MATCH (a:{str(from_node.get("label") or "")} {{name: $from_name}}) '
                        f'MATCH (b:{str(to_node.get("label") or "")} {{name: $to_name}}) '
                        f'MATCH (a)-[r:{relation_type}]->(b) '
                        'DELETE r'
                    ),
                    'params': {
                        'from_name': str(from_node.get('name') or ''),
                        'to_name': str(to_node.get('name') or ''),
                    },
                }
            )

        for node_row in list(validated_payload.get('nodes') or []):
            node_label = str(node_row.get('label') or '').strip()
            node_name = str(node_row.get('name') or '').strip()
            if (not node_label) or (not node_name):
                continue
            rollback_tasks.append(
                {
                    'query': f'MATCH (n:{node_label} {{name: $name}}) WHERE NOT (n)--() DELETE n',
                    'params': {'name': node_name},
                }
            )
        return rollback_tasks

    def _serialize_cypher_tasks(self, *, cypher_tasks: list[dict]) -> list[dict]:
        output_rows: list[dict] = []
        for task in cypher_tasks:
            output_rows.append(
                {
                    'query': str(task.get('query') or '').strip(),
                    'params': dict(task.get('params') or {}),
                }
            )
        return output_rows

    def _create_ingest_job(self, *, db: Session, content: HealthEducationContent) -> GraphIngestJob:
        job = GraphIngestJob(
            source_type='health_education_content',
            source_id=str(content.id),
            status='queued',
            source_snapshot={
                'title': str(content.title or ''),
                'summary': str(content.summary or ''),
                'source_url': str(content.source_url or ''),
                'tags': list(content.tags or []),
            },
        )
        db.add(job)
        db.flush()
        return job

    def _run_ingest_pipeline(self, *, db: Session, content: HealthEducationContent, job: GraphIngestJob) -> dict:
        # 目的：執行單一 GraphIngestJob 的抽取、驗證與寫入。
        # 為什麼：同步與背景模式共用同一套流程，確保結果一致。
        try:
            extracted_payload = self._extract_structured_payload(content=content)
            validated_payload = self._validate_and_deduplicate_payload(extracted_payload=extracted_payload)
            cypher_tasks = self._build_safe_merge_cypher(validated_payload=validated_payload)
            if self._should_auto_apply_graph_ingest():
                self._execute_cypher_tasks(cypher_tasks=cypher_tasks)
            job.status = 'success'
            job.extracted_payload = extracted_payload
            job.validated_payload = validated_payload
            job.cypher_statements = [task['query'] for task in cypher_tasks]
            db.add(job)
            db.commit()
            db.refresh(job)
            return {'ok': True, 'job': self._serialize_job(job=job)}
        except GraphIngestReviewRequiredError as error:
            job.status = 'review_required'
            job.error_code = str(error.error_code or 'review_required')
            job.error_message = str(error.error_message or '')[:500]
            if error.extracted_payload is not None:
                job.extracted_payload = error.extracted_payload
            if error.validated_payload is not None:
                job.validated_payload = error.validated_payload
            db.add(job)
            db.commit()
            db.refresh(job)
            return {'ok': False, 'job': self._serialize_job(job=job)}
        except Exception as error:
            logger.warning('graph_ingest.unexpected_failure', content_id=str(content.id), error=str(error)[:500])
            job.status = 'failed'
            job.error_code = 'graph_ingest_unexpected_failure'
            job.error_message = str(error)[:500]
            db.add(job)
            db.commit()
            db.refresh(job)
            return {'ok': False, 'job': self._serialize_job(job=job)}

    def _should_auto_apply_graph_ingest(self) -> bool:
        # 目的：判斷是否自動執行 Cypher 寫入 Neo4j。
        # 為什麼：支援以環境變數切換自動/手動模式，避免低品質抽取直接污染圖譜。
        return bool(getattr(settings, 'HEALTH_EDUCATION_GRAPH_INGEST_AUTO_APPLY', False))

    def _extract_structured_payload(self, *, content: HealthEducationContent) -> dict:
        # 目的：透過 LLM 從衛教內容抽取節點與關係。
        # 為什麼：自由文本不可直接寫入圖譜，需先轉為結構化資料。
        prompt = self._build_extract_prompt(content=content)
        self._llm_client.init_for_session(session_id=f'graph-ingest-{str(content.id)}', preferred_tier='cloud')
        route_health = self._llm_client.health_check(mode='soft')
        if not bool((route_health or {}).get('ok')):
            raise GraphIngestReviewRequiredError(
                error_code='llm_route_unavailable',
                error_message=str((route_health or {}).get('error') or '模型路由不可用'),
                extracted_payload={'health_check': route_health},
            )
        raw_text = str(self._llm_client.complete(prompt=prompt, tier='cloud') or '').strip()
        payload = self._extract_json(raw_text=raw_text)
        if not isinstance(payload, dict):
            raise GraphIngestReviewRequiredError(
                error_code='extract_json_invalid',
                error_message='LLM 抽取結果非合法 JSON',
                extracted_payload={'raw': raw_text[:2000]},
            )
        return payload


    def _build_extract_prompt(self, *, content: HealthEducationContent) -> str:
        # 目的：建立 approved 內容入圖譜抽取提示詞。
        # 為什麼：抽取格式需固定，避免後續驗證與 Cypher 轉換無法穩定運作。
        normalized_title = str(content.title or '').strip()
        normalized_summary = str(content.summary or '').strip()
        normalized_tags = ', '.join([str(tag) for tag in list(content.tags or [])])
        return (
            self._extract_prompt_template
            .replace('{{CONTENT_TITLE}}', normalized_title)
            .replace('{{CONTENT_SUMMARY}}', normalized_summary)
            .replace('{{CONTENT_TAGS}}', normalized_tags)
        )

    def _validate_and_deduplicate_payload(self, *, extracted_payload: dict) -> dict:
        # 目的：驗證抽取格式並對節點/關係去重。
        # 為什麼：避免不合法欄位或重複資料直接污染正式圖譜。
        node_rows = extracted_payload.get('nodes') if isinstance(extracted_payload.get('nodes'), list) else []
        relation_rows = extracted_payload.get('relations') if isinstance(extracted_payload.get('relations'), list) else []
        if not node_rows:
            raise GraphIngestReviewRequiredError(
                error_code='nodes_empty',
                error_message='抽取結果缺少 nodes',
                extracted_payload=extracted_payload,
            )

        normalized_nodes: list[dict] = []
        node_key_map: dict[tuple[str, str], dict] = {}
        node_id_map: dict[str, dict] = {}
        for node_row in node_rows:
            if not isinstance(node_row, dict):
                continue
            node_label = str(node_row.get('label') or '').strip()
            node_name = str(node_row.get('name') or '').strip()
            node_id = str(node_row.get('id') or '').strip()
            if (not node_label) or (not node_name) or (not node_id):
                continue
            if node_label not in ALLOWED_NODE_LABELS:
                raise GraphIngestReviewRequiredError(
                    error_code='node_label_not_allowed',
                    error_message=f'不允許的節點標籤: {node_label}',
                    extracted_payload=extracted_payload,
                )
            node_key = (node_label, node_name)
            if node_key in node_key_map:
                node_id_map[node_id] = node_key_map[node_key]
                continue
            normalized_node = {
                'id': node_id,
                'label': node_label,
                'name': node_name,
                'properties': node_row.get('properties') if isinstance(node_row.get('properties'), dict) else {},
            }
            normalized_nodes.append(normalized_node)
            node_key_map[node_key] = normalized_node
            node_id_map[node_id] = normalized_node

        normalized_relations: list[dict] = []
        relation_dedup_keys: set[tuple[str, str, str]] = set()
        for relation_row in relation_rows:
            if not isinstance(relation_row, dict):
                continue
            relation_type = str(relation_row.get('type') or '').strip()
            from_id = str(relation_row.get('from_id') or '').strip()
            to_id = str(relation_row.get('to_id') or '').strip()
            if (not relation_type) or (not from_id) or (not to_id):
                continue
            if relation_type not in ALLOWED_RELATION_TYPES:
                raise GraphIngestReviewRequiredError(
                    error_code='relation_type_not_allowed',
                    error_message=f'不允許的關係類型: {relation_type}',
                    extracted_payload=extracted_payload,
                    validated_payload={'nodes': normalized_nodes},
                )
            source_node = node_id_map.get(from_id)
            target_node = node_id_map.get(to_id)
            if source_node is None or target_node is None:
                continue
            relation_key = (source_node['id'], relation_type, target_node['id'])
            if relation_key in relation_dedup_keys:
                continue
            relation_dedup_keys.add(relation_key)
            normalized_relations.append(
                {
                    'type': relation_type,
                    'from_id': source_node['id'],
                    'to_id': target_node['id'],
                    'properties': relation_row.get('properties') if isinstance(relation_row.get('properties'), dict) else {},
                }
            )

        if not normalized_nodes:
            raise GraphIngestReviewRequiredError(
                error_code='validated_nodes_empty',
                error_message='驗證後沒有可用節點',
                extracted_payload=extracted_payload,
            )
        return {'nodes': normalized_nodes, 'relations': normalized_relations}

    def _build_safe_merge_cypher(self, *, validated_payload: dict) -> list[dict]:
        # 目的：把驗證後資料轉為安全 MERGE 任務清單。
        # 為什麼：僅允許受控 Cypher 模板，杜絕自由 SQL/Cypher 注入風險。
        cypher_tasks: list[dict] = []
        for node_row in list(validated_payload.get('nodes') or []):
            node_label = str(node_row.get('label') or '').strip()
            cypher_tasks.append(
                {
                    'query': f'MERGE (n:{node_label} {{name: $name}}) ON CREATE SET n.id = $id, n += $props ON MATCH SET n += $props',
                    'params': {
                        'id': str(node_row.get('id') or ''),
                        'name': str(node_row.get('name') or ''),
                        'props': dict(node_row.get('properties') or {}),
                    },
                }
            )

        for relation_row in list(validated_payload.get('relations') or []):
            from_node = self._find_node_by_id(validated_payload=validated_payload, node_id=str(relation_row.get('from_id') or ''))
            to_node = self._find_node_by_id(validated_payload=validated_payload, node_id=str(relation_row.get('to_id') or ''))
            if from_node is None or to_node is None:
                continue
            relation_type = str(relation_row.get('type') or '').strip()
            cypher_tasks.append(
                {
                    'query': (
                        f'MATCH (a:{str(from_node.get("label") or "")} {{name: $from_name}}) '
                        f'MATCH (b:{str(to_node.get("label") or "")} {{name: $to_name}}) '
                        f'MERGE (a)-[r:{relation_type}]->(b) '
                        'ON CREATE SET r += $props ON MATCH SET r += $props'
                    ),
                    'params': {
                        'from_name': str(from_node.get('name') or ''),
                        'to_name': str(to_node.get('name') or ''),
                        'props': dict(relation_row.get('properties') or {}),
                    },
                }
            )
        return cypher_tasks

    def _execute_cypher_tasks(self, *, cypher_tasks: list[dict]) -> None:
        for task in cypher_tasks:
            query_text = str(task.get('query') or '').strip()
            if not query_text:
                continue
            params = task.get('params') if isinstance(task.get('params'), dict) else {}
            neo4j_graph_client.execute_write_query(cypher_query=query_text, parameters=params)

    def _execute_selected_cypher_tasks(self, *, action: str, cypher_tasks: list[dict]) -> dict:
        # 目的：依 action 執行指定 Cypher 清單並回傳摘要。
        # 為什麼：查詢/寫入都需要統一格式回傳前端顯示執行結果。
        normalized_action = str(action or '').strip().lower()
        executed_count = 0
        elapsed_total_ms = 0
        detail_rows: list[dict] = []
        for task in list(cypher_tasks or []):
            query_text = str(task.get('query') or '').strip()
            if not query_text:
                continue
            params = task.get('params') if isinstance(task.get('params'), dict) else {}
            if normalized_action == 'query':
                query_rows, elapsed_ms = neo4j_graph_client.execute_read_query(cypher_query=query_text, parameters=params)
                detail_rows.append({'query': query_text, 'row_count': len(query_rows), 'elapsed_ms': int(elapsed_ms)})
                elapsed_total_ms += int(elapsed_ms)
                executed_count += 1
                continue
            elapsed_ms = neo4j_graph_client.execute_write_query(cypher_query=query_text, parameters=params)
            detail_rows.append({'query': query_text, 'elapsed_ms': int(elapsed_ms)})
            elapsed_total_ms += int(elapsed_ms)
            executed_count += 1
        return {
            'action': normalized_action,
            'executed': executed_count,
            'elapsed_ms': elapsed_total_ms,
            'details': detail_rows,
        }

    def _find_node_by_id(self, *, validated_payload: dict, node_id: str) -> dict | None:
        for node_row in list(validated_payload.get('nodes') or []):
            if str(node_row.get('id') or '') == str(node_id or ''):
                return node_row
        return None

    def _extract_json(self, *, raw_text: str) -> dict | None:
        text = str(raw_text or '').strip()
        if not text:
            return None
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            pass
        start_index = text.find('{')
        end_index = text.rfind('}')
        if start_index < 0 or end_index <= start_index:
            return None
        try:
            parsed = json.loads(text[start_index:end_index + 1])
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None

    def _serialize_job(self, *, job: GraphIngestJob) -> dict:
        return {
            'id': str(job.id),
            'source_type': str(job.source_type or ''),
            'source_id': str(job.source_id or ''),
            'status': str(job.status or ''),
            'error_code': str(job.error_code or ''),
            'error_message': str(job.error_message or ''),
            'created_at': job.created_at.isoformat() if job.created_at else None,
            'updated_at': job.updated_at.isoformat() if job.updated_at else None,
        }


class GraphIngestReviewRequiredError(Exception):
    # 目的：標記可回復的人工作業錯誤。
    # 為什麼：抽取或驗證失敗不應視為系統崩潰，而是轉入覆核佇列。

    def __init__(
        self,
        *,
        error_code: str,
        error_message: str,
        extracted_payload: dict | None = None,
        validated_payload: dict | None = None,
    ) -> None:
        super().__init__(error_message)
        self.error_code = str(error_code or '').strip()
        self.error_message = str(error_message or '').strip()
        self.extracted_payload = extracted_payload
        self.validated_payload = validated_payload


graph_ingest_service = GraphIngestService()
