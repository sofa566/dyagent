## 避免每一次 docker 容器啟動，都要執行init_db 的cypher 指令

1. 在 Dockerfile 複製 import_data.sh 到容器 / 裡，作為docker 的 EntryPoint 。
2. 在 /docker-compose.yaml 裡， 將 ./neo4j/init_db 對應到 /var/lib/neo4j/init_db 。
3. 在 import_data.sh 裡，判斷 是否有檔案 init_db.dat 且有 cypher 檔案，有的話執行，沒有的話，則不執行。
4. 在 init_db.dat 做個一次的 cypher 檔案，可以刪除或mark 它（用 // 或 # 符號 mark）。
