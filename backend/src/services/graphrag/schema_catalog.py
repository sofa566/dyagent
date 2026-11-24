from __future__ import annotations

import json
from functools import lru_cache

from src.services.graphrag.prompt_loader import load_backend_prompt


@lru_cache(maxsize=1)
def _load_graph_schema_catalog() -> dict:
    catalog_text = load_backend_prompt(relative_path='prompts/graphrag/graph_schema_catalog.json')
    catalog_data = json.loads(catalog_text)
    return catalog_data if isinstance(catalog_data, dict) else {}


def get_allowed_node_labels() -> set[str]:
    node_rows = _load_graph_schema_catalog().get('node_labels')
    if not isinstance(node_rows, list):
        return set()
    return {str(row.get('label') or '').strip() for row in node_rows if isinstance(row, dict) and str(row.get('label') or '').strip()}


def get_allowed_relation_types() -> set[str]:
    relation_rows = _load_graph_schema_catalog().get('relation_types')
    if not isinstance(relation_rows, list):
        return set()
    return {str(row.get('type') or '').strip() for row in relation_rows if isinstance(row, dict) and str(row.get('type') or '').strip()}


def render_text_to_cypher_node_schema_lines() -> str:
    node_rows = _load_graph_schema_catalog().get('node_labels')
    if not isinstance(node_rows, list):
        return ''
    line_rows: list[str] = []
    for node_row in node_rows:
        if not isinstance(node_row, dict):
            continue
        node_label = str(node_row.get('label') or '').strip()
        node_schema = str(node_row.get('cypher_schema') or '').strip()
        if not node_label or not node_schema:
            continue
        line_rows.append(f'- (:{node_label} {{{node_schema}}})')
    return '\n'.join(line_rows)


def render_text_to_cypher_relation_schema_lines() -> str:
    relation_rows = _load_graph_schema_catalog().get('relation_types')
    if not isinstance(relation_rows, list):
        return ''
    line_rows: list[str] = []
    for relation_row in relation_rows:
        if not isinstance(relation_row, dict):
            continue
        relation_pattern = str(relation_row.get('cypher_pattern') or '').strip()
        if not relation_pattern:
            continue
        line_rows.append(f'- {relation_pattern}')
    return '\n'.join(line_rows)


def render_ingest_allowed_label_lines() -> str:
    # 目的：輸出 ingest prompt 所需的「允許 Label」區塊。
    # 為什麼：讓提示詞描述與程式驗證使用同一份 schema catalog，避免規則漂移。
    node_rows = _load_graph_schema_catalog().get('node_labels')
    if not isinstance(node_rows, list):
        return ''
    line_rows: list[str] = []
    for node_row in node_rows:
        if not isinstance(node_row, dict):
            continue
        node_label = str(node_row.get('label') or '').strip()
        node_description = str(node_row.get('ingest_description') or '').strip()
        if not node_label:
            continue
        line_rows.append(f'- {node_label}：{node_description}' if node_description else f'- {node_label}')
    return '\n'.join(line_rows)


def render_ingest_allowed_relation_types() -> str:
    relation_rows = _load_graph_schema_catalog().get('relation_types')
    if not isinstance(relation_rows, list):
        return ''
    relation_types: list[str] = []
    for relation_row in relation_rows:
        if not isinstance(relation_row, dict):
            continue
        relation_type = str(relation_row.get('type') or '').strip()
        if relation_type:
            relation_types.append(relation_type)
    return ', '.join(relation_types)
