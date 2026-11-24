#!/bin/bash
set -e

# 1. 在背景啟動官方 Neo4j 服務
/startup/docker-entrypoint.sh neo4j &
NEO4J_PID=$!

# 2. 等待 Neo4j 服務就緒 (檢查 7687 Bolt 埠)
echo "⏳ 等待 Neo4j 服務啟動中..."
until cypher-shell -u neo4j -p "${NEO4J_AUTH#*/}" "RETURN 1" > /dev/null 2>&1; do
    sleep 2
done

# 3. 依 init_db.dat 設定執行 Cypher 初始化資料匯入
INIT_DB_DIR="/var/lib/neo4j/init_db"
INIT_DB_LIST_FILE="${INIT_DB_DIR}/init_db.dat"

if [ -f "${INIT_DB_LIST_FILE}" ]; then
    echo "🚀 讀取 ${INIT_DB_LIST_FILE} 並開始匯入 Cypher..."

    while IFS= read -r raw_line || [ -n "$raw_line" ]; do
        cypher_file_name="$(echo "$raw_line" | xargs)"

        if [ -z "${cypher_file_name}" ]; then
            continue
        fi

        if [[ "${cypher_file_name}" == //* ]] || [[ "${cypher_file_name}" == \#* ]]; then
            continue
        fi

        cypher_file_path="${INIT_DB_DIR}/${cypher_file_name}"

        if [ ! -f "${cypher_file_path}" ]; then
            echo "⚠️ 找不到 Cypher 檔案，略過：${cypher_file_path}"
            continue
        fi

        echo "▶ 執行：${cypher_file_name}"
        cypher-shell -u neo4j -p "${NEO4J_AUTH#*/}" -f "${cypher_file_path}"
    done < "${INIT_DB_LIST_FILE}"

    echo "🎉 Cypher 匯入流程完成！"
else
    echo "ℹ️ 未找到 ${INIT_DB_LIST_FILE}，跳過初始化資料匯入。"
fi

# 4. 將背景的 Neo4j 轉為前景運行，防止容器退出
wait $NEO4J_PID
