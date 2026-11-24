import os
import json
from typing import List, Dict, Any, Optional, Literal, Union
from pydantic import BaseModel, Field
from neo4j import GraphDatabase
from openai import OpenAI

# =========================================================
# 1. Pydantic Data Models（節點 + 關係 + 意圖分析）
# =========================================================

# -------------------- 節點 Models --------------------
class Food(BaseModel):
    id: str
    name: str
    name_en: Optional[str] = None
    category: str
    potassium_mg: Optional[float] = None
    phosphorus_mg: Optional[float] = None
    sodium_mg: Optional[float] = None
    protein_g: Optional[float] = None
    water_content: Optional[str] = None
    risk_level: Literal["低", "中", "高", "禁忌"]
    note: Optional[str] = None

class Nutrient(BaseModel):
    id: str
    name: str
    unit: str
    hd_recommend: Optional[str] = None
    pd_recommend: Optional[str] = None
    importance: Literal["低", "中", "高", "極高"] = "中"
    description: Optional[str] = None

class DietaryRule(BaseModel):
    id: str
    title: str
    content: str
    applicable_to: List[str] = Field(default_factory=list)
    priority: Literal["低", "中", "高", "極高"] = "中"
    source: Optional[str] = None

class CookingMethod(BaseModel):
    id: str
    name: str
    steps: str
    reduces: List[str] = Field(default_factory=list)
    applicable_foods: Optional[List[str]] = None
    note: Optional[str] = None

class DialysisType(BaseModel):
    id: str
    name: Literal["血液透析", "腹膜透析"]
    protein_recommend: str
    fluid_formula: str
    frequency: Optional[str] = None
    special_note: Optional[str] = None

class FAQ(BaseModel):
    id: str
    question: str
    short_answer: str
    detailed_answer: Optional[str] = None
    related_topics: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)

class Symptom(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    possible_causes: List[str] = Field(default_factory=list)
    severity_range: Optional[str] = None
    common_in: Optional[str] = None

class RedFlag(BaseModel):
    id: str
    name: str
    description: str
    urgency: Literal["立即就醫", "儘速回診", "觀察"] = "立即就醫"
    trigger_symptoms: List[str] = Field(default_factory=list)
    action_priority: Literal["最高", "高", "中"] = "最高"

class ActionAdvice(BaseModel):
    id: str
    title: str
    content: str
    type: Literal["緊急", "日常", "預防"] = "日常"
    can_do_at_home: bool = True
    related_to: List[str] = Field(default_factory=list)

# -------------------- 關係 Models（可選，用於驗證） --------------------
class ContainsRel(BaseModel):
    type: Literal["CONTAINS"] = "CONTAINS"
    amount_mg: Optional[float] = None
    amount_g: Optional[float] = None

class RestrictedByRel(BaseModel):
    type: Literal["RESTRICTED_BY"] = "RESTRICTED_BY"
    severity: Optional[str] = None

class AllowedByRel(BaseModel):
    type: Literal["ALLOWED_BY"] = "ALLOWED_BY"
    note: Optional[str] = None

class AppliesRel(BaseModel):
    type: Literal["APPLIES"] = "APPLIES"

class SubstitutesRel(BaseModel):
    type: Literal["SUBSTITUTES"] = "SUBSTITUTES"
    reason: str

class RelatedToRel(BaseModel):
    type: Literal["RELATED_TO"] = "RELATED_TO"

class SuggestsRel(BaseModel):
    type: Literal["SUGGESTS"] = "SUGGESTS"

class ReducesRel(BaseModel):
    type: Literal["REDUCES"] = "REDUCES"
    reduction_rate: Optional[str] = None

class HasRuleRel(BaseModel):
    type: Literal["HAS_RULE"] = "HAS_RULE"

class MayEscalateToRel(BaseModel):
    type: Literal["MAY_ESCALATE_TO"] = "MAY_ESCALATE_TO"

class RequiresRel(BaseModel):
    type: Literal["REQUIRES"] = "REQUIRES"

class CanCauseRel(BaseModel):
    type: Literal["CAN_CAUSE"] = "CAN_CAUSE"

class BasedOnRel(BaseModel):
    type: Literal["BASED_ON"] = "BASED_ON"

class IncludesRel(BaseModel):
    type: Literal["INCLUDES"] = "INCLUDES"

# -------------------- 意圖分析與輸出 Model --------------------
class IntentAnalysis(BaseModel):
    is_red_flag: bool
    dialysis_type: List[str] = Field(default_factory=list)
    detected_symptoms: List[str] = Field(default_factory=list)
    target_food_or_topic: List[str] = Field(default_factory=list)
    urgency_level: Optional[Literal["立即就醫", "儘速回診", "一般"]] = None

class TextToCypherOutput(BaseModel):
    intent_analysis: IntentAnalysis
    cypher_query: str
    explanation: Optional[str] = None

# =========================================================
# 2. 洗腎照護系統主類別
# =========================================================
class DialysisCareRAGSystem:
    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_pass: str, openai_api_key: str):
        self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_pass))
        self.llm_client = OpenAI(api_key=openai_api_key)

    def close(self):
        self.driver.close()

    # ------------------------------------------------------------------
    # Step A: Text-to-Cypher & 意圖抽取
    # ------------------------------------------------------------------
    def parse_user_query(self, user_query: str) -> TextToCypherOutput:
        system_prompt = """
你是一個專業的「洗腎（血液透析 / 腹膜透析）照護知識圖譜查詢轉譯器」。
你的任務是：解析使用者的自然語言問題，抽取意圖，並轉換成正確、可執行的 Neo4j Cypher 查詢。

# ======================
# 知識圖譜 Schema（請嚴格遵守）
# ======================

## Nodes（節點）
- (:Food {id, name, category, potassium_mg, phosphorus_mg, sodium_mg, protein_g, risk_level, note})
- (:Nutrient {id, name, unit, hd_recommend, pd_recommend, importance, description})
- (:Dietary_Rule {id, title, content, applicable_to, priority, source})
- (:Cooking_Method {id, name, steps, reduces, note})
- (:Dialysis_Type {id, name, protein_recommend, fluid_formula, special_note})
- (:FAQ {id, question, short_answer, detailed_answer, tags})
- (:Symptom {id, name, description, possible_causes})
- (:RedFlag {id, name, description, urgency, trigger_symptoms})
- (:ActionAdvice {id, title, content, type, can_do_at_home})

## Relations（關係）
- (:Food)-[:CONTAINS {amount_mg|amount_g}]->(:Nutrient)
- (:Food)-[:RESTRICTED_BY]->(:Dietary_Rule)
- (:Food)-[:ALLOWED_BY]->(:Dietary_Rule)
- (:Food)-[:APPLIES]->(:Cooking_Method)
- (:Food)-[:SUBSTITUTES {reason}]->(:Food)
- (:Food)-[:CAN_CAUSE]->(:Symptom)
- (:Cooking_Method)-[:REDUCES {reduction_rate}]->(:Nutrient)
- (:Dialysis_Type)-[:HAS_RULE]->(:Dietary_Rule)
- (:FAQ)-[:RELATED_TO]->(:Food | :Dietary_Rule | :Symptom | :ActionAdvice)
- (:FAQ)-[:SUGGESTS]->(:ActionAdvice)
- (:Symptom)-[:RELATED_TO]->(:Nutrient)
- (:Symptom)-[:MAY_ESCALATE_TO]->(:RedFlag)
- (:RedFlag)-[:REQUIRES]->(:ActionAdvice)
- (:ActionAdvice)-[:BASED_ON]->(:Dietary_Rule)
- (:ActionAdvice)-[:INCLUDES]->(:Cooking_Method)

# ======================
# 意圖抽取規則（Intent Analysis）
# ======================
請務必判斷並填寫以下欄位：

1. is_red_flag: bool
   - 只要出現以下任一情況，必須設為 true：
     • 廔管（瘻管）沒有震動 / 沒有沙沙聲 / 沒有 thrill
     • 突然極度喘不過氣、端坐呼吸、咳粉紅色泡沫痰
     • 明顯心悸 + 嚴重四肢無力 / 麻木
     • 意識改變、混亂、嗜睡、抽搐
     • 兩天內體重增加超過 3 公斤（或乾體重 5% 以上）
     • 楊桃相關症狀
   - 其餘一般飲食問題設為 false

2. dialysis_type: List[str]
   - 可填 "血液透析"、"腹膜透析"、"HD"、"PD"
   - 若使用者沒明確說，可留空

3. detected_symptoms: List[str]
   - 抽出所有提到的症狀名稱

4. target_food_or_topic: List[str]
   - 抽出使用者詢問的食物、營養素或主題

5. urgency_level: Optional[str]
   - 可填 "立即就醫"、"儘速回診"、"一般"

# ======================
# Cypher 查詢生成規則（重要！）
# ======================
1. **只能產生一個單一的 Cypher 查詢**，禁止使用分號 `;` 分隔多個語句。
2. 如果需要查詢多個面向，請用 `OPTIONAL MATCH` 或 `UNION` 合併在同一個查詢中。
3. 若 is_red_flag = true，優先查詢：
   MATCH (s:Symptom)-[:MAY_ESCALATE_TO]->(rf:RedFlag)-[:REQUIRES]->(a:ActionAdvice)
   WHERE s.name CONTAINS '廔管' OR s.name CONTAINS '震動' OR s.name CONTAINS 'thrill'
   RETURN rf, a
4. 若問食物可不可以吃，使用：
   MATCH (f:Food)
   WHERE f.name CONTAINS '香蕉' OR f.name CONTAINS '牛排'
   OPTIONAL MATCH (f)-[:RESTRICTED_BY|ALLOWED_BY]->(r:Dietary_Rule)
   OPTIONAL MATCH (f)-[:CONTAINS]->(n:Nutrient)
   OPTIONAL MATCH (f)-[:SUBSTITUTES]->(f2:Food)
   RETURN f, r, n, f2
5. 盡量使用 `CONTAINS` 或模糊比對，避免精確字串匹配失敗。
6. 只產生讀取查詢（禁止 CREATE、MERGE、DELETE、SET）。
7. 查詢結果請回傳有用的屬性。

請嚴格依照 TextToCypherOutput 的結構輸出。
"""
        response = self.llm_client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"使用者提問：{user_query}"}
            ],
            response_format=TextToCypherOutput,
            temperature=0.0
        )
        return response.choices[0].message.parsed

    # ------------------------------------------------------------------
    # Step B: 執行 Neo4j 查詢
    # ------------------------------------------------------------------
    # def execute_cypher(self, query: str) -> List[Dict[str, Any]]:
    #     with self.driver.session() as session:
    #         result = session.run(query)
    #         return [record.data() for record in result]
    def execute_cypher(self, query: str) -> List[Dict[str, Any]]:
    # 簡單防護：如果包含多個 statement，只取第一個
        if ";" in query:
            query = query.split(";")[0].strip()
            print(f"⚠️ 偵測到多語句，已自動只取第一句：{query}")

        with self.driver.session() as session:
            result = session.run(query)
            return [record.data() for record in result]


    # ------------------------------------------------------------------
    # Step C: 生成最終衛教建議
    # ------------------------------------------------------------------
    def generate_response(self, user_query: str, parsed_intent: TextToCypherOutput, graph_data: List[Dict[str, Any]]) -> str:
        # 紅標警訊優先處理
        if parsed_intent.intent_analysis.is_red_flag:
            advice_list = []
            for row in graph_data:
                if "a" in row and row["a"]:
                    advice_list.append(row["a"].get("content", ""))
                elif "advice" in row:
                    advice_list.append(row.get("advice", ""))

            advice_str = "\n".join([f"- {a}" for a in advice_list if a]) if advice_list else "請立即聯繫您的透析中心或前往急診室。"

            return f"""🚨 **緊急照護警訊提示** 🚨

病患當前呈現之症狀已達到**洗腎危急處置標準**。

**【建議立即採取的行動】**
{advice_str}

*請注意：本系統無法替代臨床急救診斷，請勿延誤就醫時間！*
"""

        # 一般衛教回答
        system_prompt = """
你是一位專業、溫和且嚴謹的洗腎（透析）衛教護理師。
請根據提供的圖譜資料回答使用者問題。

回答原則：
1. 說詞必須清楚、溫和、易懂。
2. 強調「水分、鉀、磷控管」與「優質蛋白質補充」。
3. 如果資料不足，請誠實說明並建議諮詢營養師或醫師。
4. 結尾一定要附上標準免責聲明。
"""
        user_content = f"""
使用者提問: {user_query}

圖譜檢索到的客觀衛教資料:
{json.dumps(graph_data, ensure_ascii=False, indent=2)}

請生成完整的衛教回答：
"""
        response = self.llm_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=0.3
        )
        return response.choices[0].message.content

    # ------------------------------------------------------------------
    # 主工作流
    # ------------------------------------------------------------------
    def run_pipeline(self, user_query: str):
        print(f"\n[1] 收到提問: {user_query}")

        # 1. 意圖解析與生成 Cypher
        parsed_output = self.parse_user_query(user_query)
        print(f"[2] 意圖解析結果: Is Red Flag = {parsed_output.intent_analysis.is_red_flag}")
        print(f"    生成的 Cypher:\n{parsed_output.cypher_query}")

        # 2. 執行 Neo4j 查詢
        graph_data = []
        if parsed_output.cypher_query.strip():
            try:
                graph_data = self.execute_cypher(parsed_output.cypher_query)
                print(f"[3] Neo4j 檢索到 {len(graph_data)} 條資料")
            except Exception as e:
                print(f"❌ Cypher 執行失敗: {e}")

        # 3. 生成最終回答
        final_answer = self.generate_response(user_query, parsed_output, graph_data)
        print(f"\n[4] 最終系統回覆:\n{final_answer}")
        return final_answer

# =========================================================
# 3. 測試執行
# =========================================================
if __name__ == "__main__":
    # 請替換成你自己的設定
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASS = os.getenv("NEO4J_PASS", os.getenv("NEO4J_PASSWORD", "change-me"))
    OPENAI_KEY = os.getenv("OPENAI_API_KEY", "your-openai-key")

    system = DialysisCareRAGSystem(NEO4J_URI, NEO4J_USER, NEO4J_PASS, OPENAI_KEY)

    try:
        # 測試 1：危急警訊
        print("=" * 60)
        system.run_pipeline("阿公做洗腎（血液透析），剛剛摸手上的廔管好像沒有沙沙的震動感了，該怎麼辦？")

        # 測試 2：日常飲食問題
        print("=" * 60)
        system.run_pipeline("我是腹膜透析患者，請問洗腎後蛋白質要怎麼補充？晚餐可以吃牛排嗎？")

        # 測試 3：食物相關
        print("=" * 60)
        system.run_pipeline("洗腎可以吃香蕉嗎？有沒有代替的水果？")

        # 洗腎可以吃香蕉嗎
        # 測試 4：食物相關
        print("=" * 60)
        system.run_pipeline("洗腎可以吃香蕉嗎？")

    finally:
        system.close()
