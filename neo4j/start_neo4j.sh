#!/usr/bin/env bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../backend/.env" || exit
: "${GRAPH_RAG_NEO4J_PASSWORD:?請在 backend/.env 設定 GRAPH_RAG_NEO4J_PASSWORD}"

docker run \
    --detach \
    --name neo4j-dialysis-db \
    --env "NEO4J_AUTH=neo4j/${GRAPH_RAG_NEO4J_PASSWORD}" \
    --env NEO4J_PLUGINS='["apoc"]' \
    --env NEO4J_apoc_export_file_enabled=true \
    --env NEO4J_dbms_security_procedures_unrestricted=apoc.* \
    --publish=7474:7474 --publish=7687:7687 \
    --volume=./data:/data \
    --volume=./logs:/logs \
    --volume=./import:/import \
    neo4j-dialysis:v1
