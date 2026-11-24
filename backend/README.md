## 圖形資料庫 neo4j 的 LABEL 和 RELATION
### LABEL:
- Food：具體食物或食材（例如：香蕉、雞胸肉、嫩豆腐）
- Nutrient：營養素（鉀、磷、鈉、蛋白質、水分、熱量）
- Dietary_Rule：明確的飲食原則或限制（例如：限鉀原則、蛋白質足夠原則、楊桃絕對禁止）
- Cooking_Method：具體烹調方法（例如：川燙去鉀法、浸泡法）
- Dialysis_Type：只能是「血液透析」或「腹膜透析」
- FAQ：常見問答形式的知識
- Symptom：臨床症狀（例如：食慾不振、心悸、四肢無力、廔管沒有震動）
- RedFlag：需要立即就醫的危急警訊
- ActionAdvice：具體可執行的處置或保健建議（例如：改善食慾的方法、口渴緩解技巧）
### RELATION:
- CONTAINS: 包含關係，Food -> Nutrient，表示一個食物含有某種營養素
- RESTRICTED_BY：限制關係，Food -> Dietary_Rule，表示某種食物受到某種飲食原則的限制
- ALLOWED_BY：允許關係，Food -> Dietary_Rule，表示某種食物受到某種飲食原則的允許
- APPLIES：適用關係，Cooking_Method -> Dietary_Rule，表示某種烹調方法適用於某種飲食原則
- SUBSTITUTES：替代關係，Food -> Food，表示某種食物可以替代另一種食物
- CAN_CAUSE：可能引起關係，Food -> Symptom，表示某種食物可能引起某種臨床症狀
- REDUCES：減少關係，Food -> Symptom，表示某種食物可能減少某種臨床症狀
- HAS_RULE：必須有的規則關係，Dialysis_Type -> Dietary_Rule，表示某種透析類型必須遵循某種飲食原則，如 "血液透析" -> "限鉀原則"
- RELATED_TO：相關關係，FAQ -> Food，表示某種FAQ與某種食物相關，如 "洗腎可以吃香蕉嗎？" 相關於 "香蕉"
- SUGGESTS：處置建議關係，FAQ -> ActionAdvice，表示某種FAQ建議某種處置或保健建議，如 "口渴怎麼辦？" 建議 "口渴緩解技巧"
- MAY_ESCALATE_TO：可能進一步發展關係，Symptom -> RedFlag，表示某種臨床症狀可能進一步發展為某種危急警訊，如 '四肢無力/麻木' -> '疑似嚴重高血鉀'
- REQUIRES：需要關係，RedFlag → ActionAdvice，表示某種危急警訊需要某種處置或保健建議，如 '疑似嚴重高血鉀' → '立即就醫'
- BASED_ON：ActionAdvice → Dietary_Rule，表示某種處置或保健建議基於某種飲食原則
- INCLUDES：ActionAdvice → Cooking_Method，表示某種處置或保健建議包括某種烹調方法

## 路徑 backend/prompts/graphrag 下的檔案
1. graph_ingest_extract_prompt_template.txt ：
   - 用於從資料庫中提取資料，並將其轉換為圖形結構的模板。
   - 會被 backend/src/services/graphrag/graph_ingest_service.py 使用。
2. text_to_cypher_system_prompt_template.txt ：
   - 用於將自然語言問句轉換為Cypher查詢語句的模板。
   - 會被 backend/src/services/graphrag/text_to_cypher_service.py 使用。
3. graphj_schema_catalog.json ：
   - 用於定義圖形結構的schema，包括節點和關係的類型、屬性等。
   - 被 backend/src/services/graphrag/schema_catalog.py 所用。
   - 用來取代 上述兩個 template 檔案中的 LABEL({{ALLOWED_LABEL_LINES}}) 和 RELATION({{ALLOWED_RELATION_TYPES}}) 兩個變數。

# 新增或修改 LABEL 和 RELATION，就是要修改 graph_schema_catalog.json 。
