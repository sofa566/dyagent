from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from time import monotonic

import httpx
from redbeat.schedulers import ensure_conf, get_redis

from src.core.config import settings
from src.services.graphrag.neo4j_client import neo4j_graph_client
from src.worker.celery_app import celery_app

_PROBE_TIMEOUT_SECONDS = 2
_WORKER_REPLY_TIMEOUT_SECONDS = 1
_STATUS_TTL_SECONDS = 15
_DEFAULT_LAYA_BASE_URL = 'http://127.0.0.1:7491'
_status_lock = asyncio.Lock()
_cached_statuses: dict[str, str] = {}
_status_expires_at = 0.0


def _probe_neo4j() -> bool:
    rows, _ = neo4j_graph_client.execute_read_query(cypher_query='RETURN 1 AS health')
    return bool(rows)


async def _probe_laya() -> bool:
    base_url = settings.DASHBOARD_LAYA_BASE_URL or settings.LINE_LAYA_BASE_URL or _DEFAULT_LAYA_BASE_URL
    async with httpx.AsyncClient(timeout=_PROBE_TIMEOUT_SECONDS, trust_env=False) as client:
        response = await client.get(f'{base_url.strip().rstrip("/")}/health')
    return response.status_code == httpx.codes.OK


def _probe_celery_worker() -> bool:
    with celery_app.connection_for_write(connect_timeout=_WORKER_REPLY_TIMEOUT_SECONDS) as connection:
        return bool(celery_app.control.ping(timeout=_WORKER_REPLY_TIMEOUT_SECONDS, connection=connection))


def _probe_celery_beat() -> bool:
    lock_key = ensure_conf(celery_app).lock_key
    return bool(lock_key and get_redis(celery_app).pttl(lock_key) > 0)


async def _resolve_status(probe: Awaitable[bool]) -> str:
    try:
        return 'ok' if await asyncio.wait_for(probe, timeout=_PROBE_TIMEOUT_SECONDS) else 'down'
    except Exception:
        return 'down'


async def _probe_dependency_statuses() -> dict[str, str]:
    neo4j_probe = (
        asyncio.to_thread(_probe_neo4j)
        if all((settings.GRAPH_RAG_NEO4J_URI, settings.GRAPH_RAG_NEO4J_USER, settings.GRAPH_RAG_NEO4J_PASSWORD))
        else None
    )
    probes = {
        'laya_serve': _probe_laya(),
        'celery_worker': asyncio.to_thread(_probe_celery_worker),
        'celery_beat': asyncio.to_thread(_probe_celery_beat),
    }
    if neo4j_probe is not None:
        probes['neo4j'] = neo4j_probe
    statuses = await asyncio.gather(*(_resolve_status(probe) for probe in probes.values()))
    return {'neo4j': 'unknown', **dict(zip(probes, statuses, strict=True))}


async def get_dashboard_dependency_statuses() -> dict[str, str]:
    # 目的：為儀表板提供最新一輪的依賴服務狀態。
    # 為什麼：多個即時串流共用探測結果，避免每兩秒重複探測相同服務。
    global _cached_statuses, _status_expires_at
    if monotonic() < _status_expires_at:
        return _cached_statuses
    async with _status_lock:
        if monotonic() >= _status_expires_at:
            _cached_statuses = await _probe_dependency_statuses()
            _status_expires_at = monotonic() + _STATUS_TTL_SECONDS
        return _cached_statuses
