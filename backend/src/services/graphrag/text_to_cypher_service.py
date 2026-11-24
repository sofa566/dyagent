from __future__ import annotations

import json
import re

from src.core.logging import get_logger
from src.services.graphrag.models import IntentAnalysis, TextToCypherResult
from src.services.graphrag.prompt_loader import load_backend_prompt
from src.services.graphrag.schema_catalog import (
    render_text_to_cypher_node_schema_lines,
    render_text_to_cypher_relation_schema_lines,
)
from src.services.llm_client import LLMClient

logger = get_logger(__name__)


TEXT_TO_CYPHER_SYSTEM_PROMPT_TEMPLATE = load_backend_prompt(
    relative_path='prompts/graphrag/text_to_cypher_system_prompt_template.txt'
)

TEXT_TO_CYPHER_SYSTEM_PROMPT = (
    TEXT_TO_CYPHER_SYSTEM_PROMPT_TEMPLATE
    .replace('{{NODE_SCHEMA_LINES}}', render_text_to_cypher_node_schema_lines())
    .replace('{{RELATION_SCHEMA_LINES}}', render_text_to_cypher_relation_schema_lines())
)


class TextToCypherService:
    # 目的：把腎友自然語言問題轉為 Cypher 與意圖分析。
    # 為什麼：GraphRAG 主線需先完成語意轉譯，才能對 Neo4j 做精準檢索。

    def __init__(self) -> None:
        self._llm_client = LLMClient()

    def parse_query(self, *, user_query: str) -> TextToCypherResult:
        # 目的：解析使用者問題並輸出結構化 text-to-cypher 結果。
        # 為什麼：後續安全檢查、查詢執行與稽核紀錄都依賴固定輸出格式。
        query_text = str(user_query or '').strip()
        if not query_text:
            logger.info('graphrag.text_to_cypher.skip_empty_query')
            return TextToCypherResult(intent_analysis=IntentAnalysis(), cypher_query='')

        prompt_text = self._build_prompt(user_query=query_text)
        logger.info('graphrag.text_to_cypher.llm.start', user_query_preview=query_text[:120], prompt_length=len(prompt_text))
        self._llm_client.init_for_session(session_id='graphrag-text2cypher', preferred_tier='cloud')
        raw_output = str(self._llm_client.complete(prompt=prompt_text, tier='cloud') or '').strip()
        logger.info('graphrag.text_to_cypher.llm.done', output_length=len(raw_output), output_preview=raw_output)
        parsed_json = self._extract_json(raw_output)
        if parsed_json is None:
            logger.warning('graphrag.text_to_cypher.parse_failed', raw_output=raw_output[:500])
            return TextToCypherResult(
                intent_analysis=IntentAnalysis(),
                cypher_query='',
                explanation='無法解析 text-to-cypher 輸出',
            )

        try:
            result = TextToCypherResult.model_validate(parsed_json)
            logger.info(
                'graphrag.text_to_cypher.model_validate_ok',
                has_cypher=bool(str(result.cypher_query or '').strip()),
                is_red_flag=bool(getattr(result.intent_analysis, 'is_red_flag', False)),
                urgency_level=str(getattr(result.intent_analysis, 'urgency_level', '') or ''),
            )
            return result
        except Exception as error:
            logger.warning('graphrag.text_to_cypher.model_validate_failed', error=str(error)[:300], parsed=parsed_json)
            return TextToCypherResult(
                intent_analysis=IntentAnalysis(),
                cypher_query='',
                explanation=f'輸出格式不符: {str(error)}',
            )

    def _build_prompt(self, *, user_query: str) -> str:
        # 目的：產生 text-to-cypher 提示詞。
        # 為什麼：將 `neo4j/main.py` 的完整 schema 與規則集中於同一來源，便於後續擴充維護。
        return f'{TEXT_TO_CYPHER_SYSTEM_PROMPT}\n\n使用者提問：{user_query}'

    def _extract_json(self, raw_text: str) -> dict | None:
        # 目的：從模型輸出中擷取 JSON 物件。
        # 為什麼：模型可能回傳額外文字，需容錯抽取第一個合法 JSON。
        text = str(raw_text or '').strip()
        if not text:
            return None

        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            pass

        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match is None:
            return None
        try:
            parsed = json.loads(json_match.group(0))
        except Exception:
            return None
        return parsed if isinstance(parsed, dict) else None


text_to_cypher_service = TextToCypherService()
