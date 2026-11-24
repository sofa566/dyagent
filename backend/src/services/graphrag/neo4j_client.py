from __future__ import annotations

from contextlib import suppress
from time import perf_counter
from typing import Any

from src.api.errors import validation_error
from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class Neo4jGraphClient:
    # 目的：封裝 Neo4j 唯讀查詢能力。
    # 為什麼：讓 GraphRAG 查詢層可獨立重用並集中管理連線與超時設定。

    def __init__(self) -> None:
        self._driver = None

    def close(self) -> None:
        # 目的：釋放 Neo4j driver 資源。
        # 為什麼：測試與短生命週期程序需要明確關閉，避免連線泄漏。
        if self._driver is None:
            return
        with suppress(Exception):
            self._driver.close()
        self._driver = None

    def execute_read_query(self, *, cypher_query: str, parameters: dict[str, Any] | None = None) -> tuple[list[dict], int]:
        # 目的：執行單次唯讀 Cypher 並回傳資料列與耗時。
        # 為什麼：GraphRAG Phase 1 需提供可觀測查詢能力供後續回答鏈路串接。
        query_text = str(cypher_query or '').strip()
        if not query_text:
            raise validation_error('Cypher 查詢不可為空')

        driver = self._ensure_driver()
        timeout_ms = max(500, int(getattr(settings, 'GRAPH_RAG_QUERY_TIMEOUT_MS', 3000) or 3000))
        start_time = perf_counter()
        with driver.session() as session:
            result = session.run(query_text, parameters or {}, timeout=(timeout_ms / 1000.0))
            rows = [record.data() for record in result]
        elapsed_ms = int((perf_counter() - start_time) * 1000)
        return rows, elapsed_ms

    def execute_write_query(self, *, cypher_query: str, parameters: dict[str, Any] | None = None) -> int:
        # 目的：執行受控寫入 Cypher 並回傳耗時。
        # 為什麼：approved 內容入圖譜需使用固定模板寫入，不走一般唯讀查詢入口。
        query_text = str(cypher_query or '').strip()
        if not query_text:
            raise validation_error('Cypher 查詢不可為空')

        driver = self._ensure_driver()
        timeout_ms = max(500, int(getattr(settings, 'GRAPH_RAG_QUERY_TIMEOUT_MS', 3000) or 3000))
        start_time = perf_counter()
        with driver.session() as session:
            session.run(query_text, parameters or {}, timeout=(timeout_ms / 1000.0))
        elapsed_ms = int((perf_counter() - start_time) * 1000)
        return elapsed_ms

    def _ensure_driver(self):
        # 目的：延遲初始化 Neo4j driver。
        # 為什麼：讓啟動時不依賴 Neo4j 可用，並避免測試環境硬連線。
        if self._driver is not None:
            return self._driver

        neo4j_uri = str(getattr(settings, 'GRAPH_RAG_NEO4J_URI', '') or '').strip()
        neo4j_user = str(getattr(settings, 'GRAPH_RAG_NEO4J_USER', '') or '').strip()
        neo4j_password = str(getattr(settings, 'GRAPH_RAG_NEO4J_PASSWORD', '') or '').strip()
        if (not neo4j_uri) or (not neo4j_user) or (not neo4j_password):
            raise validation_error('Neo4j 連線設定不完整，請檢查 GRAPH_RAG_NEO4J_URI/USER/PASSWORD')

        try:
            from neo4j import GraphDatabase
        except Exception as error:
            raise validation_error(f'Neo4j driver 未安裝或不可用: {str(error)}') from error

        logger.info('graphrag.neo4j.connect', uri=neo4j_uri)
        self._driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        return self._driver


neo4j_graph_client = Neo4jGraphClient()
