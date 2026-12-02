from datetime import datetime, timedelta

from src.api.routes import logs as logs_route
from src.models import Log


class TestLogsList:
    def test_get_logs_admin(self, client, admin_user, admin_token, db):
        log = Log(
            user_id=admin_user.id,
            level='info',
            action='test_action',
            details={'key': 'value'},
        )
        db.add(log)
        db.commit()

        response = client.get(
            '/api/logs',
            headers={'Authorization': f'Bearer {admin_token}'},
        )
        assert response.status_code == 200
        data = response.json()
        assert 'logs' in data
        assert data['total'] >= 1

    def test_get_logs_with_level_filter(self, client, admin_user, admin_token, db):
        log = Log(
            user_id=admin_user.id,
            level='error',
            action='test_action',
        )
        db.add(log)
        db.commit()

        response = client.get(
            '/api/logs?level=error',
            headers={'Authorization': f'Bearer {admin_token}'},
        )
        assert response.status_code == 200
        data = response.json()
        assert all(log_item['level'] == 'error' for log_item in data['logs'])

    def test_get_logs_pagination(self, client, admin_user, admin_token, db):
        for i in range(5):
            log = Log(
                user_id=admin_user.id,
                level='info',
                action=f'action_{i}',
            )
            db.add(log)
        db.commit()

        response = client.get(
            '/api/logs?page=1&limit=2',
            headers={'Authorization': f'Bearer {admin_token}'},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data['logs']) == 2
        assert data['total'] == 5

    def test_first_page_returns_latest_log(self, client, admin_token, db):
        recorded_at = datetime(2026, 1, 1)
        db.add_all([
            Log(level='info', action='earlier', timestamp=recorded_at),
            Log(level='info', action='latest', timestamp=recorded_at + timedelta(minutes=1)),
        ])
        db.commit()

        response = client.get('/api/logs?limit=1', headers={'Authorization': f'Bearer {admin_token}'})

        assert response.json()['logs'][0]['action'] == 'latest'

    def test_get_logs_regular_user_forbidden(self, client, regular_user, regular_user_token):
        response = client.get(
            '/api/logs',
            headers={'Authorization': f'Bearer {regular_user_token}'},
        )
        assert response.status_code == 403


class TestLogGet:
    def test_get_log_by_id(self, client, admin_user, admin_token, db):
        log = Log(
            user_id=admin_user.id,
            level='info',
            action='test_action',
        )
        db.add(log)
        db.commit()
        db.refresh(log)

        response = client.get(
            f'/api/logs/{log.id}',
            headers={'Authorization': f'Bearer {admin_token}'},
        )
        assert response.status_code == 200
        data = response.json()
        assert data['action'] == 'test_action'

    def test_get_log_nonexistent(self, client, admin_user, admin_token):
        response = client.get(
            '/api/logs/nonexistent-id',
            headers={'Authorization': f'Bearer {admin_token}'},
        )
        assert response.status_code == 404


def test_runtime_log_returns_only_recent_lines(client, admin_token, monkeypatch, tmp_path):
    path = tmp_path / 'backend.log'
    path.write_text('舊日誌\n' + '最近日誌\n' * logs_route.RUNTIME_LOG_DEFAULT_LINES, encoding='utf-8')
    monkeypatch.setattr(logs_route.settings, 'BACKEND_LOG_FILE', str(path))

    response = client.get('/api/logs/runtime', headers={'Authorization': f'Bearer {admin_token}'})

    assert response.status_code == 200
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.json()['first_line_number'] == 2
    assert response.json()['content'].splitlines() == ['最近日誌'] * logs_route.RUNTIME_LOG_DEFAULT_LINES


def test_runtime_log_filters_before_limiting_and_keeps_file_numbers(client, admin_token, monkeypatch, tmp_path):
    path = tmp_path / 'backend.log'
    dated_error = '2026-11-30 10:20:30,123 [ERROR] app.py:12 - 執行失敗'
    uvicorn_error = 'ERROR:    連線失敗'
    path.write_text(f'ERROR:    舊錯誤\n{dated_error}\nINFO:     啟動\n{uvicorn_error}\nDEBUG:    診斷\n', encoding='utf-8')
    monkeypatch.setattr(logs_route.settings, 'BACKEND_LOG_FILE', str(path))

    response = client.get('/api/logs/runtime?level=error&limit=2', headers={'Authorization': f'Bearer {admin_token}'})

    assert response.status_code == 200
    assert response.json() == {
        'status': 'ok',
        'content': f'{dated_error}\n{uvicorn_error}',
        'first_line_number': 2,
        'line_numbers': [2, 4],
    }


def test_runtime_log_preserves_file_numbers_when_byte_limit_cuts_a_line(monkeypatch, tmp_path):
    tail_byte_limit = 12
    monkeypatch.setattr(logs_route, 'RUNTIME_LOG_MAX_BYTES', tail_byte_limit)
    path = tmp_path / 'backend.log'
    path.write_bytes(b'first\nsecond line extends past the window\nlast\n\nend')

    assert logs_route._read_runtime_log_tail(path) == ('last\n\nend', 3)


def test_runtime_log_keeps_first_line_when_byte_limit_starts_on_boundary(monkeypatch, tmp_path):
    tail_content = b'last\n'
    monkeypatch.setattr(logs_route, 'RUNTIME_LOG_MAX_BYTES', len(tail_content))
    path = tmp_path / 'backend.log'
    path.write_bytes(b'first\n' + tail_content)

    assert logs_route._read_runtime_log_tail(path) == ('last', 2)


def test_runtime_log_requires_admin(client, regular_user_token):
    response = client.get('/api/logs/runtime', headers={'Authorization': f'Bearer {regular_user_token}'})

    assert response.status_code == 403


def test_runtime_log_reports_missing_file(client, admin_token, monkeypatch, tmp_path):
    monkeypatch.setattr(logs_route.settings, 'BACKEND_LOG_FILE', str(tmp_path / 'missing.log'))

    response = client.get('/api/logs/runtime', headers={'Authorization': f'Bearer {admin_token}'})

    assert response.json() == {'status': 'unavailable', 'content': ''}
