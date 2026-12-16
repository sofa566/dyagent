import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = 'dyagent'
    VERSION: str = '0.1.0'
    DEBUG: bool = True
    BACKEND_LOG_FILE: str = ''

    DATABASE_URL: str = 'postgresql://user:password@localhost:5432/dyagent'

    REDIS_URL: str = 'redis://localhost:6379'

    QDRANT_URL: str = 'http://localhost:6333'

    # GraphRAG（Neo4j）設定
    GRAPH_RAG_NEO4J_URI: str = 'bolt://localhost:7687'
    GRAPH_RAG_NEO4J_USER: str = 'neo4j'
    GRAPH_RAG_NEO4J_PASSWORD: str = ''
    GRAPH_RAG_QUERY_TIMEOUT_MS: int = 3000
    GRAPH_RAG_MAX_LIMIT: int = 30

    RAG_INDEX_MAX_CONCURRENCY: int = 1

    SECRET_KEY: str = 'your-secret-key-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    OPENAI_API_KEY: str = ''
    ANTHROPIC_API_KEY: str = ''
    GEMINI_API_KEY: str = ''  # Google Gemini
    XAI_API_KEY: str = ''     # Grok (xAI)
    # Google Picker OAuth（前端雲端硬碟選擇器）
    GOOGLE_CLIENT_ID: str = ''
    GOOGLE_API_KEY: str = ''
    # Azure OpenAI
    AZURE_OPENAI_API_KEY: str = ''
    AZURE_OPENAI_ENDPOINT: str = ''
    AZURE_OPENAI_API_VERSION: str = '2024-02-15-preview'
    AZURE_OPENAI_DEPLOYMENT: str = 'gpt-4o'
    # OpenRouter
    OPENROUTER_API_KEY: str = ''
    OPENROUTER_BASE_URL: str = 'https://openrouter.ai/api/v1'

    # LLM / LiteLLM（langchain-litellm）設定
    # 說明：
    # - LITELLM_CLOUD_PROVIDER：雲端提供者鍵（例如 openai、azure、openrouter）
    # - LITELLM_ONPREM_BASE_URL：地端推理服務的 API base_url（例如 http://localhost:8000/v1）
    # - LLM_DEFAULT_TIER：預設路由層級（cloud | onprem）
    # - LLM_TIMEOUT_SECONDS：LLM 逾時秒數（整數）
    LITELLM_CLOUD_PROVIDER: str = 'openai'
    LITELLM_ONPREM_BASE_URL: str = ''

    LLM_DEFAULT_TIER: str = 'cloud'
    LLM_TIMEOUT_SECONDS: int = 60
    # Doom loop 防護門檻（連續相同工具+輸入觸發）
    DOOM_LOOP_THRESHOLD: int = 3
    # 無可用模型路由時是否改為「硬失敗」：
    # False = 回傳骨架佔位文字（開發期不中斷；預設值以維持測試穩定）
    # True  = 回傳 503 並不寫入助理訊息
    LLM_HARD_FAIL_ON_NO_ROUTE: bool = False
    # MCP 連線測試/呼叫逾時（毫秒）
    MCP_HTTP_TIMEOUT_MS: int = 4000
    # MCP 白名單（以逗號分隔的 base_url 列表），供 /mcp/servers 顯示
    MCP_WHITELIST: str = ""
    # MCP WebSocket JSON-RPC 端點（相對路徑），如服務支援 ws(s)
    MCP_WS_PATH: str = "/ws"
    # 是否在提示中注入工具呼叫協定指引
    LLM_TOOLCALL_GUIDE: bool = True
    # ReAct 合成層設定
    REACT_MAX_STEPS: int = 3
    REACT_MAX_OBSERVATION_CHARS: int = 4000
    # LLM 成本估算表（JSON）
    # 格式：{"provider:model": {"input_per_1k": 0.005, "output_per_1k": 0.015}}
    LLM_COST_TABLE_JSON: str = ''

    # 工具策略層開關
    TOOL_EXEC_POLICY_ENABLED: bool = True
    TOOL_EXEC_REQUIRE_CONFIRM_FOR_DANGEROUS: bool = True
    TOOL_CONFIRM_TOKEN_TTL_SECONDS: int = 300

    # LINE 通道整合
    LINE_CHANNEL_SECRET: str = ''
    LINE_CHANNEL_ACCESS_TOKEN: str = ''
    LINE_WEBHOOK_VERIFY_SIGNATURE: bool = False
    LINE_DEFAULT_AGENT_ID: str = ''
    LINE_RENAL_COMPANION_AGENT_ID: str = ''
    LINE_RENAL_COMPANION_AGENT_NAME: str = '腎友陪伴'
    LINE_LAYA_BASE_URL: str = ''
    DASHBOARD_LAYA_BASE_URL: str = ''
    LINE_LAYA_ENDPOINT_PATH: str = '/v1/systemone'
    LINE_LAYA_TIMEOUT_SECONDS: int = 3
    LINE_LAYA_SCOPE_THRESHOLD: float = 0.6
    MONITORING_REMINDER_SCHEDULER_ENABLED: bool = False
    MONITORING_REMINDER_SCHEDULER_INTERVAL_SECONDS: int = 60
    MONITORING_REMINDER_MORNING_DISPATCH_TIME: str = '06:00'
    MONITORING_REMINDER_EVENING_DISPATCH_TIME: str = '21:00'
    MONITORING_BACKFILL_SCHEDULER_ENABLED: bool = True
    MONITORING_BACKFILL_FIRST_RUN_TIME: str = '00:10'
    MONITORING_BACKFILL_SECOND_RUN_TIME: str = '12:10'
    MONITORING_BACKFILL_LOOKBACK_DAYS: int = 2
    CELERY_BROKER_URL: str = ''
    CELERY_RESULT_BACKEND: str = ''
    CELERY_TIMEZONE: str = 'Asia/Taipei'
    CELERY_QUEUE_NAME: str = 'dyagent.scheduler'
    REDBEAT_REDIS_URL: str = ''
    REDBEAT_KEY_PREFIX: str = 'redbeat:'
    SCHEDULER_SCRIPT_ALLOWED_ROOTS: str = ''
    SCHEDULER_BASH_ALLOWED_PREFIXES: str = ''
    HEALTH_EDUCATION_TRUSTED_DOMAINS: str = ''
    HEALTH_EDUCATION_BLOCKED_DOMAINS: str = ''
    HEALTH_EDUCATION_TRUSTED_ONLY_MODE: bool = False
    HEALTH_EDUCATION_CHINESE_ONLY_MODE: bool = False
    HEALTH_EDUCATION_TRANSLATE_NON_ZH: bool = True
    HEALTH_EDUCATION_ROTATE_EMPTY_ALERT_THRESHOLD: int = 3
    HEALTH_EDUCATION_SEARCH_STATE_TTL_MINUTES: int = 10080
    HEALTH_EDUCATION_SEARCH_CURSOR_TTL_MINUTES: int = 1440
    HEALTH_EDUCATION_SEARCH_MAX_SCAN_LIMIT: int = 100
    # approved 後圖譜 ingest 是否自動寫入 Neo4j。
    # false：只抽取/驗證/產生 Cypher，需由人工在「再做」手動寫入。
    # true：背景任務會自動執行 Cypher 寫入。
    HEALTH_EDUCATION_GRAPH_INGEST_AUTO_APPLY: bool = False

    # 聊天歷史上下文注入（同一會話連貫）
    CHAT_HISTORY_MODE: str = 'recent'  # off | recent
    CHAT_HISTORY_MAX_MESSAGES: int = 8
    CHAT_HISTORY_MAX_TOKENS: int = 2500
    CHAT_HISTORY_INCLUDE_TOOL_TEXT: bool = False
    CHAT_RAG_DEFAULT_TOP_K: int = 5

    # 記憶層設定
    # AGENT_MEMORY_PROVIDER: off | mock | mem0_oss | mem0_platform
    AGENT_MEMORY_PROVIDER: str = 'off'
    # 記憶導向路由策略：description_only | hybrid | skill_first | memory_first
    AGENT_MEMORY_ROUTING_MODE: str = 'hybrid'
    AGENT_MEMORY_READ_ENABLED: bool = True
    AGENT_MEMORY_WRITE_ENABLED: bool = True
    AGENT_MEMORY_TOP_K: int = 5
    AGENT_MEMORY_APP_ID: str = 'dyagent'
    # 寫回策略：assistant_only | user_assistant_pair | with_error_notes
    AGENT_MEMORY_WRITE_POLICY: str = 'user_assistant_pair'
    SHORT_TERM_MEMORY_TTL_SEC: int = 3600
    SHORT_TERM_MEMORY_MAX_MESSAGES: int = 10

    # Mem0 OSS 設定
    MEM0_VECTOR_PROVIDER: str = 'qdrant'
    MEM0_QDRANT_HOST: str = 'localhost'
    MEM0_QDRANT_PORT: int = 6333
    MEM0_QDRANT_COLLECTION: str = 'dyagent_long_term_memories'
    MEM0_LLM_PROVIDER: str = 'openai'
    MEM0_LLM_API_BASE: str = ''
    MEM0_LLM_MODEL: str = ''
    MEM0_LLM_API_KEY: str = ''
    MEM0_EMBEDDER_PROVIDER: str = 'openai'
    MEM0_EMBEDDER_API_BASE: str = ''
    MEM0_EMBEDDER_MODEL: str = ''
    MEM0_EMBEDDER_API_KEY: str = ''
    # Mem0 Platform 設定
    MEM0_API_KEY: str = ''

    # Embedding 設定
    # provider: deterministic | sentence_transformers | ollama | vllm
    EMBEDDING_PROVIDER: str = 'deterministic'
    EMBEDDING_MODEL_NAME: str = 'BAAI/bge-m3'
    EMBEDDING_OLLAMA_BASE_URL: str = 'http://localhost:11434'
    EMBEDDING_VLLM_BASE_URL: str = 'http://localhost:8000/v1'

    # Router 路由門檻（0~1）
    ROUTER_EMBEDDING_THRESHOLD: float = 0.55
    # 主代理分派策略：description_only | hybrid | skill_first | memory_first
    ROUTER_ASSIGNMENT_MODE: str = 'skill_first'

    # 預設模型（依供應商與地端引擎）
    OPENAI_MODEL: str = 'gpt-4o'
    ANTHROPIC_MODEL: str = 'claude-3-5-sonnet-20240620'
    GEMINI_MODEL: str = 'gemini-1.5-pro'
    GROK_MODEL: str = 'grok-2'
    OPENROUTER_MODEL: str = 'gpt-4o'

    ONPREM_PROVIDER: str = 'ollama'  # ollama | vllm
    ONPREM_MODEL: str = 'qwen2.5:7b'
    OLLAMA_BASE_URL: str = ''   # 例如 http://localhost:11434
    VLLM_BASE_URL: str = ''     # 例如 http://localhost:8000/v1
    LITELLM_ONPREM_API_KEY: str = 'none'  # 如需 OpenAI 相容 API，可用佔位鍵

    # 資料快取目錄（ZIP 解壓縮、暫存檔）
    DATA_CACHE_PATH: str = '/tmp/dyagent-cache'

    # HTML 技能互動設定
    SKILL_INTERACTION_TTL_SEC: int = 1800
    SKILL_UI_TOKEN_TTL_SEC: int = 600
    SKILL_UI_TOKEN_SECRET: str = 'change-this-skill-ui-token-secret'
    # 以逗號分隔的 SKILL.md 掃描目錄（相對路徑以 repo root 為基準）
    SKILL_REGISTRY_PATHS: str = 'tools,.opencode/skills'
    # Skill 路由規則權重與優先策略（可透過環境變數調整）
    SKILL_ROUTER_NAME_WEIGHT: int = 4
    SKILL_ROUTER_TRIGGER_WEIGHT: int = 3
    SKILL_ROUTER_ROUTE_INTENT_WEIGHT: int = 2
    SKILL_ROUTER_DESCRIPTION_WEIGHT: int = 1
    SKILL_ROUTER_FORMAT_BOOST: int = 20
    SKILL_ROUTER_MAX_TOKEN_SCORE_LEN: int = 12
    SKILL_ROUTER_HUMANIZER_HINTS: str = '潤稿,润稿,人性化,去 ai 味,去ai味,改自然,自然一點,自然一点'
    SKILL_ROUTER_PDF_HINTS: str = 'pdf,報告pdf,履歷pdf,proposal pdf'
    SKILL_ROUTER_DOCX_HINTS: str = 'docx,word,文档,文件,公文,合同,套模板'
    SKILL_INTENT_AMBIGUOUS_TOKENS: str = '台灣,臺灣,taiwan,我要,我想,幫我,請幫我,麻煩幫我,查詢,查一下,有哪些,有什麼,什麼,哪個,是否'

    # Secrets provider 設定
    # env | vault | aws | gcp | k8s
    SECRETS_PROVIDER: str = 'env'
    # 預留連線設定（實際實作可替換為對應 SDK），此處僅作為占位
    VAULT_ADDR: str = ''
    VAULT_TOKEN: str = ''
    VAULT_PATH_PREFIX: str = ''
    AWS_REGION: str = ''
    GCP_PROJECT_ID: str = ''
    K8S_NAMESPACE: str = ''

    # Pydantic v2 設定（取代舊式 class Config）
    model_config = SettingsConfigDict(env_file='.env', case_sensitive=True, extra='allow')


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()


def validate_llm_settings() -> None:
    """檢查 LLM 相關設定並記錄提示。

    - 若同時缺少雲端與地端端點，僅記錄警告（開發環境允許）
    - 檢查 LLM_DEFAULT_TIER 是否為 cloud/onprem
    - 確保逾時為正整數
    """
    # 注意：此處避免引用 src.core.logging 以免與 settings 形成循環依賴
    log = logging.getLogger("config")
    cloud = settings.LITELLM_CLOUD_PROVIDER
    onprem = settings.LITELLM_ONPREM_BASE_URL
    tier = (settings.LLM_DEFAULT_TIER or "").lower()
    timeout = settings.LLM_TIMEOUT_SECONDS

    if not cloud and not onprem:
        log.warning("llm.config.missing_providers: 未設定雲端與地端提供者，僅能回傳骨架輸出")
    if tier not in {"cloud", "onprem"}:
        log.warning("llm.config.invalid_default_tier: value=%s expect=%s", tier, "cloud|onprem")
    if not isinstance(timeout, int) or timeout <= 0:
        log.warning("llm.config.invalid_timeout: value=%s expect=>0 int", timeout)
    if settings.DOOM_LOOP_THRESHOLD <= 0:
        log.warning("config.invalid_doom_loop_threshold: value=%s expect=>0 int", settings.DOOM_LOOP_THRESHOLD)
    if settings.REACT_MAX_STEPS <= 0:
        log.warning("config.invalid_react_max_steps: value=%s expect=>0 int", settings.REACT_MAX_STEPS)
    if settings.REACT_MAX_OBSERVATION_CHARS < 500:
        log.warning("config.invalid_react_max_observation_chars: value=%s expect=>=500 int", settings.REACT_MAX_OBSERVATION_CHARS)
    if (settings.CHAT_HISTORY_MODE or '').lower() not in {"off", "recent"}:
        log.warning("config.invalid_chat_history_mode: value=%s expect=off|recent", settings.CHAT_HISTORY_MODE)
    if settings.CHAT_HISTORY_MAX_MESSAGES < 0:
        log.warning("config.invalid_chat_history_max_messages: value=%s expect=>=0 int", settings.CHAT_HISTORY_MAX_MESSAGES)
    if settings.CHAT_HISTORY_MAX_TOKENS < 0:
        log.warning("config.invalid_chat_history_max_tokens: value=%s expect=>=0 int", settings.CHAT_HISTORY_MAX_TOKENS)
    if settings.HEALTH_EDUCATION_ROTATE_EMPTY_ALERT_THRESHOLD <= 0:
        log.warning(
            "config.invalid_health_education_rotate_empty_alert_threshold: value=%s expect=>0 int",
            settings.HEALTH_EDUCATION_ROTATE_EMPTY_ALERT_THRESHOLD,
        )
    if settings.HEALTH_EDUCATION_SEARCH_STATE_TTL_MINUTES <= 0:
        log.warning(
            "config.invalid_health_education_search_state_ttl_minutes: value=%s expect=>0 int",
            settings.HEALTH_EDUCATION_SEARCH_STATE_TTL_MINUTES,
        )
    if settings.HEALTH_EDUCATION_SEARCH_CURSOR_TTL_MINUTES <= 0:
        log.warning(
            "config.invalid_health_education_search_cursor_ttl_minutes: value=%s expect=>0 int",
            settings.HEALTH_EDUCATION_SEARCH_CURSOR_TTL_MINUTES,
        )
    if settings.HEALTH_EDUCATION_SEARCH_MAX_SCAN_LIMIT <= 0:
        log.warning(
            "config.invalid_health_education_search_max_scan_limit: value=%s expect=>0 int",
            settings.HEALTH_EDUCATION_SEARCH_MAX_SCAN_LIMIT,
        )
    router_assignment_mode = str(settings.ROUTER_ASSIGNMENT_MODE or '').strip().lower()
    if router_assignment_mode not in {'description_only', 'hybrid', 'skill_first', 'memory_first'}:
        log.warning(
            "config.invalid_router_assignment_mode: value=%s expect=description_only|hybrid|skill_first|memory_first",
            settings.ROUTER_ASSIGNMENT_MODE,
        )
    memory_provider = str(settings.AGENT_MEMORY_PROVIDER or '').strip().lower()
    if memory_provider not in {'off', 'mock', 'mem0_oss', 'mem0_platform'}:
        log.warning(
            "config.invalid_agent_memory_provider: value=%s expect=off|mock|mem0_oss|mem0_platform",
            settings.AGENT_MEMORY_PROVIDER,
        )
    memory_routing_mode = str(settings.AGENT_MEMORY_ROUTING_MODE or '').strip().lower()
    if memory_routing_mode not in {'description_only', 'hybrid', 'skill_first', 'memory_first'}:
        log.warning(
            "config.invalid_agent_memory_routing_mode: value=%s expect=description_only|hybrid|skill_first|memory_first",
            settings.AGENT_MEMORY_ROUTING_MODE,
        )
    if settings.AGENT_MEMORY_TOP_K <= 0:
        log.warning("config.invalid_agent_memory_top_k: value=%s expect=>0 int", settings.AGENT_MEMORY_TOP_K)
    if settings.SHORT_TERM_MEMORY_TTL_SEC <= 0:
        log.warning("config.invalid_short_term_memory_ttl_sec: value=%s expect=>0 int", settings.SHORT_TERM_MEMORY_TTL_SEC)
    if settings.SHORT_TERM_MEMORY_MAX_MESSAGES <= 0:
        log.warning(
            "config.invalid_short_term_memory_max_messages: value=%s expect=>0 int",
            settings.SHORT_TERM_MEMORY_MAX_MESSAGES,
        )
    if settings.GRAPH_RAG_QUERY_TIMEOUT_MS <= 0:
        log.warning(
            "config.invalid_graph_rag_query_timeout_ms: value=%s expect=>0 int",
            settings.GRAPH_RAG_QUERY_TIMEOUT_MS,
        )
    if settings.GRAPH_RAG_MAX_LIMIT <= 0:
        log.warning(
            "config.invalid_graph_rag_max_limit: value=%s expect=>0 int",
            settings.GRAPH_RAG_MAX_LIMIT,
        )
