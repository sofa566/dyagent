from __future__ import annotations

from pathlib import Path

BACKEND_ROOT_PATH = Path(__file__).resolve().parents[3]


def load_backend_prompt(*, relative_path: str) -> str:
    # 目的：由 backend 目錄載入可維護的 prompt 文字檔。
    # 為什麼：GraphRAG 的 label/schema 常會調整，改成檔案集中管理可降低遺漏風險。
    normalized_relative_path = str(relative_path or '').strip().lstrip('/').replace('\\', '/')
    if not normalized_relative_path:
        raise ValueError('relative_path 不可為空')
    prompt_file_path = BACKEND_ROOT_PATH / normalized_relative_path
    if not prompt_file_path.exists():
        raise FileNotFoundError(f'找不到 prompt 檔案: {prompt_file_path}')
    return prompt_file_path.read_text(encoding='utf-8').strip()
