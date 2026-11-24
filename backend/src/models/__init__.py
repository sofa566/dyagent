import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.types import CHAR, TypeDecorator

from src.core.database import Base


# Cross-dialect UUID type that works on SQLite and PostgreSQL
class GUID(TypeDecorator):
    """Platform-independent GUID/UUID type.

    Uses PostgreSQL's UUID type when available; otherwise stores as CHAR(36).
    """

    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == 'postgresql':
            return value
        if isinstance(value, uuid.UUID):
            return str(value)
        return str(uuid.UUID(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(value)


class User(Base):
    __tablename__ = 'users'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 提醒：如需存取使用者日誌，請於查詢層以 user_id 過濾 Log 表（為避免測試環境多重映射，暫不在此建立關聯）


class AccessPermission(Base):
    # 目的：定義系統可授權的權限鍵（permission key）與說明。
    # 為什麼：將權限從硬編碼搬到資料層，支援動態角色管理與一致驗證。
    __tablename__ = 'access_permissions'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    key = Column(String(100), nullable=False, unique=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class AccessRole(Base):
    # 目的：定義可指派給使用者或群組的業務角色。
    # 為什麼：以角色聚合多個權限，降低逐一對使用者授權的維運成本。
    __tablename__ = 'access_roles'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    code = Column(String(60), nullable=False, unique=True)
    name = Column(String(100), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    is_system = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class AccessRolePermission(Base):
    # 目的：記錄角色與權限的多對多對應。
    # 為什麼：讓角色權限可獨立維護，並支援權限變更即時生效。
    __tablename__ = 'access_role_permissions'
    __table_args__ = (
        UniqueConstraint('role_id', 'permission_id', name='uq_access_role_permission'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    role_id = Column(GUID(), ForeignKey('access_roles.id'), nullable=False)
    permission_id = Column(GUID(), ForeignKey('access_permissions.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class AccessGroup(Base):
    # 目的：定義使用者群組，作為角色批次授權載體。
    # 為什麼：同權限人員可透過群組一次管理，避免大量個別維護。
    __tablename__ = 'access_groups'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    code = Column(String(60), nullable=False, unique=True)
    name = Column(String(100), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class UserRoleBinding(Base):
    # 目的：建立使用者與角色的多對多直掛關係。
    # 為什麼：保留個別使用者的授權彈性，符合 B 模式需求。
    __tablename__ = 'user_role_bindings'
    __table_args__ = (
        UniqueConstraint('user_id', 'role_id', name='uq_user_role_binding'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=False)
    role_id = Column(GUID(), ForeignKey('access_roles.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class GroupRoleBinding(Base):
    # 目的：建立群組與角色的多對多關係。
    # 為什麼：群組可繼承角色，提供可擴充的大量帳號授權模型。
    __tablename__ = 'group_role_bindings'
    __table_args__ = (
        UniqueConstraint('group_id', 'role_id', name='uq_group_role_binding'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    group_id = Column(GUID(), ForeignKey('access_groups.id'), nullable=False)
    role_id = Column(GUID(), ForeignKey('access_roles.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class GroupPermissionBinding(Base):
    # 目的：建立群組與權限的多對多直掛關係。
    # 為什麼：群組可直接配置權限，降低僅透過角色間接管理的操作成本。
    __tablename__ = 'group_permission_bindings'
    __table_args__ = (
        UniqueConstraint('group_id', 'permission_id', name='uq_group_permission_binding'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    group_id = Column(GUID(), ForeignKey('access_groups.id'), nullable=False)
    permission_id = Column(GUID(), ForeignKey('access_permissions.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class UserGroupBinding(Base):
    # 目的：建立使用者與群組的多對多關係。
    # 為什麼：使用者可加入多群組並取得群組角色聯集權限。
    __tablename__ = 'user_group_bindings'
    __table_args__ = (
        UniqueConstraint('user_id', 'group_id', name='uq_user_group_binding'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=False)
    group_id = Column(GUID(), ForeignKey('access_groups.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class AccessAuditLog(Base):
    # 目的：記錄角色、群組與綁定關係的變更稽核軌跡。
    # 為什麼：符合授權治理需求，可追蹤誰在何時調整了哪些權限。
    __tablename__ = 'access_audit_logs'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    actor_user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    action = Column(String(80), nullable=False)
    target_type = Column(String(50), nullable=False)
    target_id = Column(String(64), nullable=True)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.now)


class Workspace(Base):
    __tablename__ = 'workspaces'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    # 為降低測試環境之映射衝突風險，暫不在此建立到 Agent 的關聯
    # 如需查詢某工作區的代理者，請於查詢層以 workspace_id 過濾 Agent 表


class Agent(Base):
    __tablename__ = 'agents'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    description = Column(Text, default='')
    system_prompt = Column(Text, nullable=True)
    model_type = Column(Enum('local', 'cloud', name='model_type'), nullable=False)
    agent_class = Column(Enum('master', 'public', 'tasked', 'private', name='agent_class_enum'), nullable=False, default='tasked')
    enabled = Column(Boolean, nullable=False, default=True)
    # 代理者是否為主代理（Router）
    is_router = Column(Boolean, nullable=False, default=False)
    model_config = Column(JSON, default=dict)
    function_profile_id = Column(GUID(), ForeignKey('function_profiles.id'), nullable=True)
    workspace_id = Column(GUID(), ForeignKey('workspaces.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 簡化關聯以避免測試環境重複映射衝突（如需反向關聯，於查詢層處理）


class Conversation(Base):
    __tablename__ = 'conversations'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)  # 一般使用者的會話歸屬
    agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=False)
    title = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    last_interacted_at = Column(DateTime, default=datetime.now)
    # 簡化：避免在測試環境建立 ORM 關聯，改以查詢層透過外鍵進行串接


class Message(Base):
    __tablename__ = 'messages'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=False)
    role = Column(Enum('user', 'assistant', name='message_role'), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)

    # 以 conversation_id 關聯，測試中不建立 ORM relationship，避免重複映射


class LineChannelSession(Base):
    # 目的：管理 LINE 使用者與內部 Conversation/Agent 的對應狀態。
    # 為什麼：LINE 雙向對話需要長期識別、人工接手模式與代理指派資訊。
    __tablename__ = 'line_channel_sessions'
    __table_args__ = (
        UniqueConstraint('line_user_id', name='uq_line_channel_sessions_line_user_id'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    line_user_id = Column(String(128), nullable=False)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=False)
    assigned_agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=True)
    bound_patient_id = Column(GUID(), ForeignKey('renal_patients.id'), nullable=True)
    binding_status = Column(String(32), nullable=False, default='pending_name')
    binding_name = Column(String(100), nullable=True)
    binding_phone = Column(String(32), nullable=True)
    bound_at = Column(DateTime, nullable=True)
    mode = Column(Enum('bot', 'human', name='line_session_mode_enum'), nullable=False, default='bot')
    status = Column(Enum('active', 'inactive', 'archived', name='line_session_status_enum'), nullable=False, default='active')
    last_inbound_at = Column(DateTime, nullable=True)
    last_outbound_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class LineMessage(Base):
    # 目的：保存 LINE 入站與出站訊息內容與發送者屬性。
    # 為什麼：需支援客服介面追蹤、法遵稽核與推送重送排查。
    __tablename__ = 'line_messages'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    session_id = Column(GUID(), ForeignKey('line_channel_sessions.id'), nullable=False)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=True)
    direction = Column(Enum('inbound', 'outbound', name='line_message_direction_enum'), nullable=False)
    sender_type = Column(Enum('user', 'agent', 'operator', 'system', name='line_sender_type_enum'), nullable=False)
    content = Column(Text, nullable=False)
    line_message_id = Column(String(128), nullable=True)
    reply_token = Column(String(120), nullable=True)
    operator_user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class WebSearchQueryState(Base):
    # 目的：保存同一組 Web 搜尋條件的分頁進度與續抓狀態。
    # 為什麼：避免每次搜尋都回到第一批結果，讓營運可連續匯入新候選內容。
    __tablename__ = 'web_search_query_states'
    __table_args__ = (
        UniqueConstraint('user_id', 'fingerprint', name='uq_web_search_query_state_user_fingerprint'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    fingerprint = Column(String(128), nullable=False)
    query_payload = Column(JSON, default=dict)
    keywords = Column(JSON, default=list)
    operator = Column(String(8), nullable=False, default='AND')
    sort = Column(String(20), nullable=False, default='relevance')
    time_range = Column(String(20), nullable=False, default='30d')
    include_domains = Column(JSON, default=list)
    page_size = Column(Integer, nullable=False, default=5)
    offset_next = Column(Integer, nullable=False, default=0)
    cursor = Column(String(1024), nullable=True)
    has_more = Column(Boolean, nullable=False, default=True)
    version = Column(Integer, nullable=False, default=1)
    expires_at = Column(DateTime, nullable=True)
    last_executed_at = Column(DateTime, nullable=True)
    last_success_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class WebSearchExecutionLog(Base):
    # 目的：記錄每次 Web 搜尋呼叫的條件、結果摘要與錯誤資訊。
    # 為什麼：提供搜尋可追溯性，便於排查重複匯入與工具回傳異常。
    __tablename__ = 'web_search_execution_logs'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    query_state_id = Column(GUID(), ForeignKey('web_search_query_states.id'), nullable=True)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    source_name = Column(String(120), nullable=False)
    mcp_tool_name = Column(String(120), nullable=False)
    request_payload = Column(JSON, default=dict)
    result_summary = Column(JSON, default=dict)
    success = Column(Boolean, nullable=False, default=False)
    error_code = Column(String(80), nullable=True)
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class Document(Base):
    __tablename__ = 'documents'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default='uploaded')
    last_error = Column(Text, nullable=True)
    indexed_at = Column(DateTime, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.now)

    # 同上：查詢時以 agent_id 過濾


class Log(Base):
    __tablename__ = 'logs'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    level = Column(Enum('debug', 'info', 'warning', 'error', name='log_level'), nullable=False)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(GUID(), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(45), nullable=True)
    timestamp = Column(DateTime, default=datetime.now)

    # 反向關聯由 User.logs 的 backref 提供


# 全域 MCP 連線註冊表（由管理者維護）
class MCPConnection(Base):
    __tablename__ = 'mcp'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, default='')
    enabled = Column(Boolean, default=True)
    # 傳輸模式：remote（HTTP/WS，預設）或 stdio（後續可擴充）
    transport = Column(Enum('remote', 'stdio', name='mcp_transport'), nullable=False, default='remote')
    # 遠端直連欄位
    base_url = Column(String(500), nullable=True)
    auth = Column(JSON, default=dict)            # { token?, api_key?, headers? }
    progress_field = Column(String(200), nullable=True)
    eta_field = Column(String(200), nullable=True)
    # 本機啟動（預留，未實作）
    command = Column(String(300), nullable=True)
    args = Column(JSON, default=list)
    env = Column(JSON, default=dict)
    # 輸入結構（JSON Schema，可選，用於表單渲染與驗證）
    input_schema = Column(JSON, default=dict)
    execution_policy = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# 全域 Skill 註冊表（由管理者維護）- 相容 Claude Skills
class SkillEntry(Base):
    __tablename__ = 'skills'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, default='')
    enabled = Column(Boolean, default=True)
    # 執行類型：webhook 或 python（預設 webhook）- 舊版欄位
    type = Column(Enum('webhook', 'python', name='skill_type_enum'), nullable=False, default='webhook')
    # webhook 參數
    endpoint_url = Column(Text, nullable=True)
    http_method = Column(String(8), nullable=False, default='POST')
    headers = Column(JSON, default=dict)
    timeout_ms = Column(Integer, nullable=False, default=8000)
    # python handler：package.module:function
    python_handler = Column(String(255), nullable=True)
    # executable command：例如 uvx/npx/java/python
    command = Column(Text, nullable=True)
    # 輸入結構（JSON Schema）
    input_schema = Column(JSON, default=dict)
    # Claude Skills 相容欄位
    skill_type = Column(String(20), nullable=True, default='executable')  # prompt | executable | hybrid
    prompt_template = Column(Text, nullable=True)  # SKILL.md 內容（提示詞模板）
    zip_bundle = Column(LargeBinary, nullable=True)  # 完整 ZIP 檔案
    references = Column(JSON, nullable=True)  # 解壓後的 references/ 內容（JSON 快取）
    execution_policy = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# 全域函式協定模板（Functions）- 相容 OpenAI Function Calling
class FunctionProfile(Base):
    __tablename__ = 'function_profiles'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    provider = Column(String(50), nullable=True)
    template = Column(Text, nullable=True)  # 舊版提示詞模板（向後相容）
    description = Column(Text, default='')
    enabled = Column(Boolean, default=True)
    version = Column(Integer, nullable=False, default=1)
    references = Column(JSON, nullable=True)  # Claude Skill 的 references/ 內容
    # OpenAI Function Calling 格式欄位
    parameters = Column(JSON, nullable=True)  # OpenAI JSON Schema 格式
    handler_type = Column(String(20), nullable=True, default='internal')  # internal | webhook | mcp
    handler_config = Column(JSON, nullable=True)  # 執行配置（endpoint URL、MCP server 等）
    execution_policy = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# RAG 資料集註冊表（公有/代理者私有）
class RagDataset(Base):
    __tablename__ = 'rag_datasets'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    scope = Column(Enum('global', 'agent_private', name='rag_scope'), nullable=False)
    agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=True)
    owner_user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    sensitivity = Column(Enum('normal', 'confidential', 'restricted', name='rag_sensitivity'), nullable=False, default='normal')
    vector_backend = Column(String(50), nullable=True)
    index_name = Column(String(150), nullable=True)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# 多代理協作 Session（Orchestrator ReAct 生命週期）
class MultiAgentSession(Base):
    """職責：記錄一次多代理協作的完整生命週期，包含分解計畫、ReAct 步驟、合成結果與自評。
    存在原因：與單代理 Conversation 分開，避免污染既有訊息層，並支援重試與可觀測性。
    """
    __tablename__ = 'multi_agent_sessions'
    __table_args__ = {'extend_existing': True}

    id              = Column(GUID(), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=False)
    router_agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=False)
    user_message    = Column(Text, nullable=False)
    status          = Column(
                        Enum('planning', 'running', 'synthesizing', 'evaluating', 'done', 'failed',
                             name='mas_status'),
                        nullable=False, default='planning')
    react_step      = Column(Integer, nullable=False, default=0)
    max_steps       = Column(Integer, nullable=False, default=3)
    plan_json       = Column(JSON, default=dict)    # 本輪 LLM 分解計畫（每次重試覆寫）
    synthesis       = Column(Text, nullable=True)   # 最終合成回覆
    eval_ok         = Column(Boolean, nullable=True)  # 最後一次自評結果
    created_at      = Column(DateTime, default=datetime.now)
    updated_at      = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# 多代理協作子任務（每個 Session 可有多個 Task）
class MultiAgentTask(Base):
    """職責：記錄 Orchestrator 分配給單一子代理的任務描述、執行狀態與輸出結果。
    存在原因：正規化子任務資料，支援依賴關係、失敗追蹤與合成輸入。
    """
    __tablename__ = 'multi_agent_tasks'
    __table_args__ = {'extend_existing': True}

    id          = Column(GUID(), primary_key=True, default=uuid.uuid4)
    session_id  = Column(GUID(), ForeignKey('multi_agent_sessions.id'), nullable=False)
    task_index  = Column(Integer, nullable=False)     # 本輪中的序號（0-based）
    agent_id    = Column(GUID(), ForeignKey('agents.id'), nullable=False)
    task_desc   = Column(Text, nullable=False)         # 注入前置背景後的任務描述
    depends_on  = Column(JSON, default=list)           # [task_index, ...] 前置依賴
    status      = Column(
                    Enum('pending', 'running', 'done', 'failed', 'skipped',
                         name='mat_status'),
                    nullable=False, default='pending')
    result_text = Column(Text, nullable=True)          # 子代理完整輸出文字
    error       = Column(Text, nullable=True)
    started_at  = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)


# LLM 每輪審計紀錄
class LlmTurn(Base):
    __tablename__ = 'llm_turns'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=False)
    agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=False)
    message_user_id = Column(GUID(), ForeignKey('messages.id'), nullable=True)
    message_assistant_id = Column(GUID(), ForeignKey('messages.id'), nullable=True)
    provider = Column(String(50), nullable=True)
    model = Column(String(120), nullable=True)
    tier = Column(String(20), nullable=True)
    system_prompt_snapshot = Column(Text, nullable=True)
    context_snapshot = Column(JSON, default=dict)
    usage = Column(JSON, default=dict)
    cost_usd = Column(Numeric(12, 6), nullable=True)
    latency_ms = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default='success')
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class LlmCostPolicy(Base):
    # 目的：定義公司/群組/個人/代理者四層成本與 token 預算政策。
    # 為什麼：將治理門檻持久化，讓告警與阻擋可依同一來源一致判斷。
    __tablename__ = 'llm_cost_policies'
    __table_args__ = (
        UniqueConstraint('scope_type', 'scope_id', name='uq_llm_cost_policy_scope'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    scope_type = Column(String(20), nullable=False)  # company | group | user | agent
    scope_id = Column(GUID(), nullable=True)
    enabled = Column(Boolean, nullable=False, default=True)
    enforcement_mode = Column(String(20), nullable=False, default='warn_only')  # warn_only | hard_limit
    monthly_input_tokens_limit = Column(Integer, nullable=True)
    monthly_total_tokens_limit = Column(Integer, nullable=True)
    monthly_cost_usd_limit = Column(Numeric(12, 6), nullable=True)
    warn_thresholds = Column(JSON, default=list)  # 例如 [50, 80, 100]
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class LlmCostAlertEvent(Base):
    # 目的：記錄成本門檻告警事件。
    # 為什麼：治理流程需要可追溯事件來支援觀測、通知與稽核對帳。
    __tablename__ = 'llm_cost_alert_events'
    __table_args__ = (
        UniqueConstraint('policy_id', 'window_start', 'metric_key', 'threshold_percent', name='uq_llm_cost_alert_dedupe'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    policy_id = Column(GUID(), ForeignKey('llm_cost_policies.id'), nullable=False)
    scope_type = Column(String(20), nullable=False)
    scope_id = Column(GUID(), nullable=True)
    metric_key = Column(String(40), nullable=False)  # monthly_input_tokens | monthly_total_tokens | monthly_cost_usd
    threshold_percent = Column(Integer, nullable=False)
    current_value = Column(Numeric(18, 6), nullable=False)
    limit_value = Column(Numeric(18, 6), nullable=False)
    usage_percent = Column(Numeric(8, 2), nullable=False)
    enforcement_mode = Column(String(20), nullable=False, default='warn_only')
    status = Column(String(20), nullable=False, default='warned')  # warned | blocked
    window_start = Column(DateTime, nullable=False)
    window_end = Column(DateTime, nullable=False)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.now)


class ToolExecutionAudit(Base):
    # 目的：紀錄工具策略決策與最終執行結果。
    # 為什麼：工具執行改由風險策略控管後，需提供可追溯的稽核與配額依據。
    __tablename__ = 'tool_execution_audits'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=True)
    agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=True)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=True)
    tool_name = Column(String(160), nullable=False)
    tool_type = Column(String(20), nullable=True)
    risk_level = Column(String(20), nullable=False, default='safe')
    cost_class = Column(String(20), nullable=False, default='free')
    allowlist_passed = Column(Boolean, nullable=False, default=True)
    confirmation_required = Column(Boolean, nullable=False, default=False)
    confirmation_passed = Column(Boolean, nullable=False, default=True)
    quota_passed = Column(Boolean, nullable=False, default=True)
    status = Column(String(20), nullable=False, default='allowed')
    deny_reason = Column(String(80), nullable=True)
    payload_keys = Column(JSON, default=list)
    cost_estimate = Column(Numeric(12, 6), nullable=True)
    latency_ms = Column(Integer, nullable=True)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.now)


class ToolExecutionConfirmation(Base):
    # 目的：儲存危險工具二次確認的一次性 token。
    # 為什麼：避免僅用布林旗標造成重放與偽造，需提供 TTL 與單次消耗能力。
    __tablename__ = 'tool_execution_confirmations'
    __table_args__ = (
        UniqueConstraint('token_hash', name='uq_tool_execution_confirmation_token_hash'),
        {'extend_existing': True},
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    token_hash = Column(String(128), nullable=False)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=False)
    agent_id = Column(GUID(), ForeignKey('agents.id'), nullable=True)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=True)
    tool_name = Column(String(160), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class SkillInteraction(Base):
    """目的：儲存 HTML 技能的多步驟互動狀態。
    為什麼：executable skill 每次為新 subprocess，需將流程狀態持久化以支援 submit/back/resume。
    """
    __tablename__ = 'skill_interactions'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=False)
    tool_name = Column(String(100), nullable=False)
    skill_id = Column(GUID(), ForeignKey('skills.id'), nullable=True)
    status = Column(String(20), nullable=False, default='active')
    current_step = Column(String(50), nullable=True)
    state_json = Column(JSON, default=dict)
    ui_session_nonce = Column(String(120), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class ChatAttachment(Base):
    """目的：保存聊天附件的二進位檔案 metadata。
    為什麼：聊天請求僅傳遞 attachment_id，工具執行時再依需求載入與轉換內容。
    """

    __tablename__ = 'chat_attachments'
    __table_args__ = {'extend_existing': True}

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID(), ForeignKey('conversations.id'), nullable=True)
    user_id = Column(GUID(), ForeignKey('users.id'), nullable=False)
    filename = Column(String(255), nullable=False)
    ext = Column(String(20), nullable=False, default='')
    mime_type = Column(String(120), nullable=False, default='application/octet-stream')
    file_path = Column(String(700), nullable=False)
    size_bytes = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False, default='uploaded')
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    expires_at = Column(DateTime, nullable=True)


# 目的：對外維持 `from src.models import ...` 相容匯出。
# 為什麼：腎友照護模組模型獨立於 `renal_care.py`，但既有程式仍從 `src.models` 匯入。
from src.models import renal_care as _renal_care  # noqa: E402

DialysisEvent = _renal_care.DialysisEvent
DialysisSession = _renal_care.DialysisSession
FollowUpCase = _renal_care.FollowUpCase
HealthEducationContent = _renal_care.HealthEducationContent
HealthEducationDeliveryLog = _renal_care.HealthEducationDeliveryLog
GraphIngestJob = _renal_care.GraphIngestJob
HealthEducationSourceRule = _renal_care.HealthEducationSourceRule
MonitoringRecord = _renal_care.MonitoringRecord
MonitoringReminderDeliveryLog = _renal_care.MonitoringReminderDeliveryLog
MonitoringReminderJob = _renal_care.MonitoringReminderJob
MonitoringReminderPolicy = _renal_care.MonitoringReminderPolicy
PatientPortalLink = _renal_care.PatientPortalLink
RenalPatient = _renal_care.RenalPatient
ScheduledTask = _renal_care.ScheduledTask
ScheduledTaskRun = _renal_care.ScheduledTaskRun
ScheduledTaskTemplate = _renal_care.ScheduledTaskTemplate
