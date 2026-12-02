import os
import re
import stat
import uuid
from pathlib import Path
from typing import BinaryIO, Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from src.api.errors import forbidden_error
from src.core.config import settings
from src.core.database import get_db
from src.middleware.auth import get_current_user
from src.middleware.rbac import check_permission
from src.models import Log, User
from src.services.access_control_service import access_control_service

router = APIRouter()
RUNTIME_LOG_MAX_BYTES = 64 * 1024
RUNTIME_LOG_DEFAULT_LINES = 100
RUNTIME_LOG_MAX_LINES = 1000
RuntimeLogLevel = Literal['debug', 'info', 'warning', 'error']
_RUNTIME_LOG_LEVEL_PATTERN = re.compile(
    r'^(?:\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:[,.]\d+)? \[(DEBUG|INFO|WARNING|ERROR|CRITICAL)\]'
    r'|(DEBUG|INFO|WARNING|ERROR|CRITICAL):)\s'
)


def _scan_log_prefix(log_file: BinaryIO, prefix_bytes: int) -> tuple[int, bool]:
    line_breaks = 0
    at_line_start = True
    while prefix_bytes:
        chunk = log_file.read(min(prefix_bytes, RUNTIME_LOG_MAX_BYTES))
        if not chunk:
            raise OSError('執行日誌在讀取時被截短')
        line_breaks += chunk.count(b'\n')
        at_line_start = chunk.endswith(b'\n')
        prefix_bytes -= len(chunk)
    return line_breaks, at_line_start


def _read_runtime_log_tail(path: Path) -> tuple[str, int | None]:
    # 目的：讀取普通日誌檔尾端與第一筆顯示行的檔案行號。
    # 為什麼：分段計算前綴換行數，避免將整份檔案載入記憶體。
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), 'rb') as log_file:
        file_stat = os.fstat(log_file.fileno())
        if not stat.S_ISREG(file_stat.st_mode):
            raise OSError('執行日誌不是普通檔案')
        start_offset = max(0, file_stat.st_size - RUNTIME_LOG_MAX_BYTES)
        line_breaks, at_line_start = _scan_log_prefix(log_file, start_offset)
        content = log_file.read(RUNTIME_LOG_MAX_BYTES)
    if not at_line_start:
        first_line_end = content.find(b'\n')
        if first_line_end != -1:
            content = content[first_line_end + 1:]
            line_breaks += 1
    if not content:
        return '', None
    lines = content.decode('utf-8', errors='replace').removesuffix('\n').split('\n')
    return '\n'.join(line.removesuffix('\r') for line in lines), line_breaks + 1


def _matches_runtime_log_level(line: str, level: RuntimeLogLevel) -> bool:
    match = _RUNTIME_LOG_LEVEL_PATTERN.match(line)
    return bool(match and (match[1] or match[2]).lower() == level)


def _select_runtime_log_lines(path: Path, level: RuntimeLogLevel | None, limit: int) -> list[tuple[int, str]]:
    content, first_line_number = _read_runtime_log_tail(path)
    if first_line_number is None:
        return []
    lines = enumerate(content.split('\n'), start=first_line_number)
    return [(number, line) for number, line in lines if level is None or _matches_runtime_log_level(line, level)][-limit:]


@router.get('/logs')
async def get_logs(
    level: str | None = None,
    action: str | None = None,
    user_id: str | None = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 目的：依條件分頁回傳系統日誌。
    # 為什麼：先依時間排序，儀表板只取第一頁時才能看到最新紀錄。
    if not (
        check_permission(current_user, 'logs.read', db=db)
        or check_permission(current_user, 'read_logs', db=db)
    ):
        raise forbidden_error()

    query = db.query(Log)

    if level:
        query = query.filter(Log.level == level)
    if action:
        query = query.filter(Log.action == action)
    if user_id:
        query = query.filter(Log.user_id == user_id)

    total = query.count()
    logs = query.order_by(Log.timestamp.desc(), Log.id.desc()).offset((page - 1) * limit).limit(limit).all()

    return {
        'logs': [
            {
                'id': str(log_row.id),
                'user_id': str(log_row.user_id) if log_row.user_id else None,
                'level': log_row.level,
                'action': log_row.action,
                'resource_type': log_row.resource_type,
                'resource_id': str(log_row.resource_id) if log_row.resource_id else None,
                'details': log_row.details,
                'ip_address': log_row.ip_address,
                'timestamp': log_row.timestamp.isoformat() if log_row.timestamp else None,
            }
            for log_row in logs
        ],
        'total': total,
        'page': page,
        'limit': limit,
    }


@router.get('/logs/runtime')
def get_runtime_log(
    response: Response,
    level: RuntimeLogLevel | None = None,
    limit: int = Query(RUNTIME_LOG_DEFAULT_LINES, ge=1, le=RUNTIME_LOG_MAX_LINES),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 目的：提供管理員查看後端執行日誌。
    # 為什麼：執行日誌與稽核紀錄不同，可能含有敏感的診斷資訊。
    capability = access_control_service.resolve_effective_capability(db, current_user)
    if 'admin' not in capability.role_codes or 'logs.read' not in capability.permissions:
        raise forbidden_error()
    response.headers['Cache-Control'] = 'no-store'
    path = Path(settings.BACKEND_LOG_FILE)
    if not path.is_absolute():
        return {'status': 'unconfigured', 'content': ''}
    try:
        lines = _select_runtime_log_lines(path, level, limit)
        return {
            'status': 'ok',
            'content': '\n'.join(line for _, line in lines),
            'first_line_number': lines[0][0] if lines else None,
            'line_numbers': [number for number, _ in lines],
        }
    except OSError:
        return {'status': 'unavailable', 'content': ''}


@router.get('/logs/{log_id}')
async def get_log(
    log_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not (
        check_permission(current_user, 'logs.read', db=db)
        or check_permission(current_user, 'read_logs', db=db)
    ):
        raise forbidden_error()

    from src.api.errors import not_found_error

    try:
        uuid.UUID(str(log_id))
    except ValueError as error:
        raise not_found_error('Log', log_id) from error

    log = db.query(Log).filter(Log.id == log_id).first()
    if not log:
        raise not_found_error('Log', log_id)

    return {
        'id': str(log.id),
        'user_id': str(log.user_id) if log.user_id else None,
        'level': log.level,
        'action': log.action,
        'resource_type': log.resource_type,
        'resource_id': str(log.resource_id) if log.resource_id else None,
        'details': log.details,
        'ip_address': log.ip_address,
        'timestamp': log.timestamp.isoformat() if log.timestamp else None,
    }
