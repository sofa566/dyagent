import asyncio

from src.services import dashboard_health_service as health


def test_dependency_failure_does_not_hide_other_statuses(monkeypatch):
    # 目的：驗證服務異常與未設定狀態可獨立顯示。
    # 為什麼：單一探測失敗不應中斷儀表板的即時更新。
    async def fail_laya():
        raise OSError('連線失敗')

    monkeypatch.setattr(health.settings, 'GRAPH_RAG_NEO4J_PASSWORD', '')
    monkeypatch.setattr(health, '_probe_laya', fail_laya)
    monkeypatch.setattr(health, '_probe_celery_worker', lambda: True)
    monkeypatch.setattr(health, '_probe_celery_beat', lambda: False)

    assert asyncio.run(health._probe_dependency_statuses()) == {
        'neo4j': 'unknown',
        'laya_serve': 'down',
        'celery_worker': 'ok',
        'celery_beat': 'down',
    }


def test_configured_neo4j_is_probed(monkeypatch):
    async def healthy_laya():
        return True

    monkeypatch.setattr(health.settings, 'GRAPH_RAG_NEO4J_PASSWORD', '測試密碼')
    monkeypatch.setattr(health, '_probe_neo4j', lambda: True)
    monkeypatch.setattr(health, '_probe_laya', healthy_laya)
    monkeypatch.setattr(health, '_probe_celery_worker', lambda: True)
    monkeypatch.setattr(health, '_probe_celery_beat', lambda: True)

    assert asyncio.run(health._probe_dependency_statuses())['neo4j'] == 'ok'


def test_dashboard_reuses_recent_probe_results(monkeypatch):
    # 目的：驗證同時載入儀表板只會發起一輪探測。
    # 為什麼：每條即時串流都各自執行探測會增加外部服務負載。
    probe_count = 0

    async def probe():
        nonlocal probe_count
        probe_count += 1
        await asyncio.sleep(0)
        return {'neo4j': 'ok'}

    async def read_concurrently():
        await asyncio.gather(health.get_dashboard_dependency_statuses(), health.get_dashboard_dependency_statuses())

    monkeypatch.setattr(health, '_probe_dependency_statuses', probe)
    monkeypatch.setattr(health, '_status_expires_at', 0.0)
    monkeypatch.setattr(health, '_cached_statuses', {})
    monkeypatch.setattr(health, '_status_lock', asyncio.Lock())

    asyncio.run(read_concurrently())

    assert probe_count == 1
