from __future__ import annotations

import re

from src.core.config import settings


class CypherGuardService:
    # 目的：提供 Cypher 安全檢查與正規化。
    # 為什麼：LLM 產生的查詢需先過唯讀防護，避免誤寫圖譜資料。

    _FORBIDDEN_PATTERNS = (
        r'\bcreate\b',
        r'\bmerge\b',
        r'\bdelete\b',
        r'\bset\b',
        r'\bremove\b',
        r'\bdrop\b',
        r'\bcall\s+dbms\b',
        r'\bload\s+csv\b',
        r'\bapoc\.(?:periodic|export|load)\b',
    )

    _ALLOWED_START_PREFIXES = (
        'match',
        'optional match',
        'with',
        'unwind',
        'call',
    )

    def validate_and_normalize(self, *, cypher_query: str) -> tuple[bool, str, str | None]:
        # 目的：驗證 Cypher 是否符合唯讀安全規範並正規化。
        # 為什麼：Phase 1 需要在執行查詢前先攔截高風險語句與異常輸出。
        normalized_query = self._normalize_whitespace(str(cypher_query or '').strip())
        if not normalized_query:
            return False, '', 'empty_query'

        if ';' in normalized_query:
            return False, '', 'multiple_statements_not_allowed'

        lowered_query = normalized_query.lower()
        if not any(lowered_query.startswith(prefix) for prefix in self._ALLOWED_START_PREFIXES):
            return False, '', 'query_prefix_not_allowed'

        if 'return ' not in f'{lowered_query} ':
            return False, '', 'return_clause_required'

        for forbidden_pattern in self._FORBIDDEN_PATTERNS:
            if re.search(forbidden_pattern, lowered_query):
                return False, '', 'write_operation_detected'

        safe_query = self._apply_limit_guard(normalized_query)
        return True, safe_query, None

    def _normalize_whitespace(self, query: str) -> str:
        return re.sub(r'\s+', ' ', str(query or '').strip())

    def _apply_limit_guard(self, query: str) -> str:
        # 目的：確保查詢包含可控 LIMIT 並限制上限。
        # 為什麼：避免單次查詢返回過大結果造成延遲或記憶體壓力。
        safe_limit = max(1, int(getattr(settings, 'GRAPH_RAG_MAX_LIMIT', 30) or 30))
        matched_limit = re.search(r'\blimit\s+(\d+)\b', query, flags=re.IGNORECASE)
        if matched_limit is None:
            return f'{query} LIMIT {safe_limit}'

        current_limit = int(matched_limit.group(1))
        if current_limit <= safe_limit:
            return query

        return re.sub(r'\blimit\s+\d+\b', f'LIMIT {safe_limit}', query, flags=re.IGNORECASE)


cypher_guard_service = CypherGuardService()
