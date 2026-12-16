# FROM dhi.io/neo4j:2026-debian-dev
FROM neo4j:2026.09.0-ubi10
#FROM dhi.io/neo4j:5-debian-dev

# 複製 Cypher 資料與腳本,不需要了，用 volumns mapping
# COPY init_db.cypher /var/lib/neo4j/import/init_db.cypher
COPY import_data.sh /import_data.sh

# 賦予執行權限
RUN chmod +x /import_data.sh

# 覆蓋預設 Entrypoint
ENTRYPOINT ["/import_data.sh"]
