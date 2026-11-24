docker run \
    --detach \
    --name neo4j-dialysis-db \
    --env "NEO4J_AUTH=neo4j/${NEO4J_PASSWORD:-change-me}" \
    --env NEO4J_PLUGINS='["apoc"]' \
    --env NEO4J_apoc_export_file_enabled=true \
    --env NEO4J_dbms_security_procedures_unrestricted=apoc.* \
    --publish=7474:7474 --publish=7687:7687 \
    --volume=./data:/data \
    --volume=./logs:/logs \
    --volume=./import:/import \
    neo4j-dialysis:v1
