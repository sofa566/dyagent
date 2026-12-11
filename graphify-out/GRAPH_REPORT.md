# Graph Report - dyagent  (2026-11-27)

## Corpus Check
- 228 files · ~204,088 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 5, .example 2, .ini 1)

## Summary
- 2984 nodes · 8455 edges · 171 communities (121 shown, 50 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 290 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- health education service /   init  
- chat tests / answer assembler service
- errors / admin dashboard
- agents / rag
- chat / events
- graph ingest service / llm client
- multi agent orchestrator tests / chat
- scheduler task service / scheduler tasks api tests
- memory service / base
- cost usage service /   init  
- access control tests / private agent access tests
- access control / line integration
- chat / chat router
- chat / conftest
- chat
- skills admin
- health education api tests / renal care
- taiwan finance news sources / taiwan news
- chat router / chat router skill mode tests
- mcp client / mcp
- tool policy service / tool policy service tests
- conftest / auth
- skill registry / skill registry tests
- line integration /   init  
- package / vite.config
- react synthesis / react synthesis tests
- multi agent orchestrator tests / document convert tests
- config / tasks
- rag / rag vectorizer
- skill executor
- health education
- skill edit / skills
- renal care nurse
- functions admin /   init  
- spec003 integration tests / chat
- mcps admin / rbac
- spec003 integration tests
- rag tests / chat agent rag routing tests
-   init   / agent llm config api tests
- monitoring reminder service
- main.js
- users / user edit
- line integration api tests
- skill interaction service / skill interaction service tests
- open meteo / llm client
- monitoring backfill service
- qdrant service / qdrant service tests
- agents tests
- 20260803 0010 drop users role column / 20260803 0008 seed system access roles
- multi agent orchestrator tests / chat
- logs tests / logs
- chat attachment service / chat attachments api tests
- chat router / memory service
- line onboarding service
- dashboard health service / dashboard health service tests
- rag
- renal care api tests /   init  
- renal monitoring service / health education api tests
- access control service
- secrets
- chat / chat skill intent overlap tests
- .eslintrc
- patient auth line
- scheduler tasks
- cost usage api tests /   init  
- 20260909 0024 add inactive to line session status enum / skill ui
- cost usage
- monitoring compliance
- rag tests / rag
- patient portal auth service
- skill ui token service / skill ui token service tests
- rag
- renal dashboard
- mcp client
- auth tests
- multi agent orchestrator tests
- users tests
- renal care patient
- line integration
- rag / rag tests
- renal care / renal dashboard
- monitoring reminder dispatcher
- scheduler management / reminder schedule
- 20260905 0021 renal care poc tables / 20260917 0029 health education source rules
- rag / rag tests
- schema catalog / graph ingest service
- renal dialysis service
- renal patients
- users
- chat
- permission service / chat router
- redis service
- access control tests
- mcp tests
- scheduler management
- 20260701 0006 conversation fk cascade
- multi agent orchestrator tests / chat
- embedding service / rag vectorizer
- reminder schedule / scheduler management
- renals
- 20260324 0001 spec003 schema
- renal demo data service
- agent llm / create agent
- 20260826 0014 tool exec policy audit
- 20260915 0027 scheduler templates and executors
- rag tests /   init  
- neo4j client
- mcp edit / functions
- scheduler management
- 20260328 0002 multi agent session task
- 20260404 0003 agent class enabled
- 20260517 0005 chat attachments
- 20260731 0007 access control tables
- 20260807 0011 group permission bindings
- 20260826 0015 tool exec confirmation tokens
- 20260830 0017 llm cost policies alerts
- 20260902 0020 line channel sessions messages
- 20260907 0023 line session auto binding
- 20260910 0025 monitoring reminder tables
- 20260914 0026 scheduled tasks tables
- 20260916 0028 health education tables
- 20261013 0030 graph ingest jobs
- 20261016 0031 web search query states
- text to cypher system prompt template / graph ingest extract prompt
-   init  
- rag tests
- env
- 20260327 0001 add references to function profiles
- 20260328 0001 phase5 openai claude compat
- 20260408 0004 skill command
- 20260814 0013 agent class private
- 20260830 0016 llm turn indexes
- chat
- 20260803 0009 drop legacy roles table
- 20260807 0012 add users enabled
- chat
- chat
- mcp
- rbac
- graph ingest from approved content tests
- health reminder / health source rules
- access control / agent llm config
- login / register
- rag datasets
- reminder schedule
- api
- access control / users
- logs / dashboard
- line console
- renals
- renals
- requirements
- line join qr large
- line join qr medium
- line join qr small
- README
- access control
- agent llm config
- dashboard
- dashboard
- renal care nurse
- pyproject

## God Nodes (most connected - your core abstractions)
1. `User` - 287 edges
2. `validation_error()` - 151 edges
3. `not_found_error()` - 119 edges
4. `forbidden_error()` - 96 edges
5. `check_permission()` - 87 edges
6. `Agent` - 84 edges
7. `HealthEducationService` - 83 edges
8. `ChatRouter` - 83 edges
9. `SchedulerTaskService` - 51 edges
10. `require_permission()` - 47 edges

## Surprising Connections (you probably didn't know these)
- `health_education_dispatch 排程執行器` --conceptually_related_to--> `個人化衛教推薦`  [INFERRED]
  frontend/src/pages/scheduler-management.html → frontend/src/pages/renal-care-patient.html
- `腎友主檔` --conceptually_related_to--> `每日監測回報合規`  [INFERRED]
  frontend/src/pages/renals.html → frontend/src/pages/reminder-schedule.html
- `Function Profile 執行策略` --semantically_similar_to--> `MCP 執行策略`  [INFERRED] [semantically similar]
  frontend/src/pages/functions.html → frontend/src/pages/mcp-edit.html
- `建立表單的 master 強制啟用` --semantically_similar_to--> `編輯表單的 master 強制啟用`  [INFERRED] [semantically similar]
  frontend/src/pages/create-agent.html → frontend/src/pages/edit-agent.html
- `內嵌 Schema 的透析意圖分析與 Cypher 提示詞` --semantically_similar_to--> `目錄驅動的唯讀 Cypher 查詢模板`  [INFERRED] [semantically similar]
  backend/text_to_cypher_system_prompt.txt → backend/prompts/graphrag/text_to_cypher_system_prompt_template.txt

## Import Cycles
- 2-file cycle: `backend/src/models/__init__.py -> backend/src/models/renal_care.py -> backend/src/models/__init__.py`

## Hyperedges (group relationships)
- **附件選取、暫存、顯示與送出** — frontend_src_pages_chat_attachmentsstate, frontend_src_pages_chat_renderattachmenttray, frontend_src_pages_chat_buildattachmentcontext, frontend_src_pages_chat_getuploadedattachmentids, frontend_src_pages_chat_sse [EXTRACTED 1.00]
- **從聊天串流開啟技能介面，再由嵌入頁面送出動作** — frontend_src_pages_chat_sse, frontend_src_pages_chat_openskillui, frontend_src_pages_chat_activeskilluicontext, frontend_src_pages_chat_skill_ui_frame, frontend_src_pages_chat_submitskilluiaction [EXTRACTED 1.00]
- **LINE 關懷流程四階段** — frontend_src_pages_renal_care_nurse_line_關懷對話與衛教, frontend_src_pages_renal_care_nurse_自然語言理解, frontend_src_pages_renal_care_nurse_本人確認資料, frontend_src_pages_renal_care_nurse_context_evidence, frontend_src_pages_renal_care_nurse_個人化衛教 [EXTRACTED 1.00]
- **透析、趨勢與 AI 照護共用個案選取** — frontend_src_pages_renal_care_nurse_今日透析療程, frontend_src_pages_renal_care_nurse_個案七日趨勢, frontend_src_pages_renal_care_nurse_ai_智慧照護 [EXTRACTED 1.00]
- **派送後同步檢視結果、回報與紀錄** — frontend_src_pages_reminder_schedule_dispatchmanually, frontend_src_pages_reminder_schedule_loadcompliance, frontend_src_pages_reminder_schedule_loadlogs [EXTRACTED 1.00]
- **病患單頁登入、載入與呈現** — frontend_src_pages_renal_care_patient_tryloginwithmagictoken, frontend_src_pages_renal_care_patient_loadpatientdata, frontend_src_pages_renal_care_patient_renderdashboard [EXTRACTED 1.00]
- **以衛教模板啟用固定單篇或輪替選項，固定模式須選核准文章** — frontend_src_pages_scheduler_management_health_education_dispatch, frontend_src_pages_scheduler_management_fixed_dispatch, frontend_src_pages_scheduler_management_rotating_dispatch, frontend_src_pages_scheduler_management_approved_health_contents [EXTRACTED 1.00]

## Communities (171 total, 50 thin omitted)

### Community 0 - "health education service /   init  "
Cohesion: 0.06
Nodes (3): WebSearchQueryState, HealthEducationService, walk()

### Community 1 - "chat tests / answer assembler service"
Cohesion: 0.07
Nodes (31): AgentBase, AgentCreate, AgentResponse, Config, AgentUpdate, AnswerAssemblerService, CypherGuardService, GuardrailsService (+23 more)

### Community 2 - "errors / admin dashboard"
Cohesion: 0.07
Nodes (32): api_exception_handler(), APIException, general_exception_handler(), http_exception_handler(), service_unavailable_error(), unauthorized_error(), _ensure_renal_companion_agent(), _ensure_weather_skill_open_meteo() (+24 more)

### Community 3 - "agents / rag"
Cohesion: 0.10
Nodes (48): forbidden_error(), not_found_error(), bind_agent_function_profile(), bind_agent_rag_datasets(), _build_agent_execute_permission_key(), _build_agent_execute_permission_keys(), _build_dataset_execute_permission_keys(), _can_read_agent_integrations() (+40 more)

### Community 4 - "chat / events"
Cohesion: 0.06
Nodes (33): _can_access_private_agent(), chat_entry_router(), create_conversation(), _create_conversation_with_fallback(), delete_conversation(), _extract_reference_urls(), _fetch_reference_text(), forget_my_long_term_memory() (+25 more)

### Community 5 - "graph ingest service / llm client"
Cohesion: 0.07
Nodes (11): _pick_worker_by_llm(), GraphIngestReviewRequiredError, GraphIngestService, TextToCypherService, LLMClient, _default_skill_md_llm_complete(), test_graph_ingest_service_auto_mode_executes_write(), test_graph_ingest_service_invalid_label_to_review_required() (+3 more)

### Community 6 - "multi agent orchestrator tests / chat"
Cohesion: 0.05
Nodes (25): _build_agent_execute_permission_key(), _build_agent_execute_permission_keys(), _estimate_worker_description_score(), _estimate_worker_memory_score(), _extract_agent_skill_names(), _extract_routing_message(), _pick_explicit_named_worker(), _pick_public_with_skill() (+17 more)

### Community 7 - "scheduler task service / scheduler tasks api tests"
Cohesion: 0.09
Nodes (14): ScheduledTask, ScheduledTaskRun, ScheduledTaskTemplate, SchedulerTaskService, _create_template(), _ensure_scheduler_tables(), test_scheduler_seed_keeps_existing_system_task_user_changes(), test_scheduler_task_bash_disallow_unsafe_operator() (+6 more)

### Community 8 - "memory service / base"
Cohesion: 0.10
Nodes (12): MemoryHealth, MemoryProvider, MemorySnippet, MemoryWriteResult, Mem0Provider, MockMemoryProvider, MemoryRetrieveResult, MemoryService (+4 more)

### Community 9 - "cost usage service /   init  "
Cohesion: 0.13
Nodes (5): LlmCostAlertEvent, LlmCostPolicy, CostGuardDecision, CostUsageService, CostWindow

### Community 10 - "access control tests / private agent access tests"
Cohesion: 0.11
Nodes (23): AccessGroup, AccessPermission, AccessRole, AccessRolePermission, GroupPermissionBinding, GroupRoleBinding, UserGroupBinding, UserRoleBinding (+15 more)

### Community 11 - "access control / line integration"
Cohesion: 0.18
Nodes (38): validation_error(), bind_group_permissions(), bind_group_roles(), bind_user_groups(), bind_user_roles(), _build_group_code(), create_access_group(), create_access_role() (+30 more)

### Community 12 - "chat / chat router"
Cohesion: 0.06
Nodes (23): _apply_custom_toolcall_guide(), _build_agent_overrides(), _build_capability_prompt(), _build_chat_rag_context(), _build_memory_context(), _orchestrate_stream(), chat_stream(), _create_llm_turn_record() (+15 more)

### Community 13 - "chat / conftest"
Cohesion: 0.06
Nodes (25): _apply_tool_payload_defaults(), _gen(), _build_rag_citation_block(), _build_route_decision_event_for_tool(), _extract_readable_text_from_tool_result(), _fallback_general_answer(), _handle_skill_mode_result(), _gen_hb() (+17 more)

### Community 14 - "chat"
Cohesion: 0.06
Nodes (43): activeSkillUiContext, activeToolCard, agent.text, agentTaskBadges, allRagDatasets, attachmentsState, autoRoutingMode, bindPolicyConfirmAction (+35 more)

### Community 15 - "skills admin"
Cohesion: 0.11
Nodes (21): _build_master_agent_llm_overrides(), clear_skill_tests(), clear_skill_zip(), create_from_claude_skill_zip(), create_skill(), delete_skill(), get_skill(), import_claude_skill_zip() (+13 more)

### Community 16 - "health education api tests / renal care"
Cohesion: 0.10
Nodes (37): GraphIngestJob, HealthEducationContent, _ensure_health_education_tables(), _stub_graph_ingest_background(), test_health_education_approve_graph_ingest_failure_goes_review_required(), test_health_education_approve_triggers_graph_ingest_success(), test_health_education_block_rule_with_www_matches_root_domain(), test_health_education_clear_rejected_contents() (+29 more)

### Community 17 - "taiwan finance news sources / taiwan news"
Cohesion: 0.09
Nodes (22): _dispatch(), _load_skill_input(), main(), convert(), _err(), _get(), build_default_prompt(), run() (+14 more)

### Community 18 - "chat router / chat router skill mode tests"
Cohesion: 0.11
Nodes (4): ChatRouter, test_multi_agent_provider_isolation_env_restored(), test_extract_interactive_skill_result_from_stdout_json(), test_extract_interactive_skill_result_ignore_non_mode_output()

### Community 19 - "mcp client / mcp"
Cohesion: 0.11
Nodes (3): connect_mcp(), MCPClient, _worker()

### Community 20 - "tool policy service / tool policy service tests"
Cohesion: 0.13
Nodes (8): _serialize_tool_execution_audit(), ToolExecutionAudit, ToolExecutionConfirmation, ToolPolicyDecision, ToolPolicyService, test_dashboard_overview_includes_tool_policy_anomaly_fields(), test_list_tool_execution_audits_returns_filtered_rows(), TestToolPolicyService

### Community 21 - "conftest / auth"
Cohesion: 0.11
Nodes (22): get_me(), login(), register(), create_access_token(), get_password_hash(), verify_password(), TokenResponse, UserBase (+14 more)

### Community 22 - "skill registry / skill registry tests"
Cohesion: 0.13
Nodes (23): _find_prefer_skill_name(), _first_meaningful_line(), get_skill_registry(), get_skill_rule_router(), _is_valid_trigger_token(), _parse_constraints(), _parse_csv_hints(), _parse_routes() (+15 more)

### Community 23 - "line integration /   init  "
Cohesion: 0.15
Nodes (32): _allow_message_by_laya_http(), _allow_message_by_laya_scope(), _apply_monitoring_correction(), _build_correction_changes_text(), _build_laya_scope_request_payload(), _build_measurements_from_text(), _build_monitoring_draft_key(), _clear_monitoring_draft() (+24 more)

### Community 24 - "package / vite.config"
Cohesion: 0.07
Nodes (31): dependencies, echarts@^6.1.0, marked@^17.0.5, @widgetjs/tree@^1.8.3, devDependencies, eslint@^8.56.0, prettier@^3.2.5, vite@^5.0.12 (+23 more)

### Community 25 - "react synthesis / react synthesis tests"
Cohesion: 0.13
Nodes (8): ReActConfig, ReActStep, ReActSynthesis, WeatherDomainHeuristics, test_react_action_then_final(), fake_llm(), fake_tool(), test_react_weather_keyword_fallback_when_planner_invalid_json()

### Community 26 - "multi agent orchestrator tests / document convert tests"
Cohesion: 0.09
Nodes (7): convert_document(), convert_document_to_markdown(), test_convert_document_returns_not_found_for_missing_file(), test_convert_document_to_markdown_with_mocked_docling(), _make_agent(), TestClassifyRouting, fake_embed()

### Community 27 - "config / tasks"
Cohesion: 0.15
Nodes (6): get_settings(), Settings, validate_llm_settings(), get_logger(), execute_task_run(), trigger_scheduled_task()

### Community 28 - "rag / rag vectorizer"
Cohesion: 0.11
Nodes (20): _agent_collection_name(), _count_active_index_jobs(), _extract_pdf_page_texts_with_pypdf(), _extract_pdf_text_with_pypdf(), _extract_pdf_text_with_pypdf_from_path(), _extract_text_for_indexing(), _extract_text_for_indexing_from_path(), _index_max_concurrency() (+12 more)

### Community 29 - "skill executor"
Cohesion: 0.14
Nodes (15): cleanup_work_dir(), _ensure_cache_dir(), execute_script(), execute_skill(), _extract_first_json_object(), _extract_script_controls(), extract_skill_ui_dir(), extract_skill_zip() (+7 more)

### Community 30 - "health education"
Cohesion: 0.20
Nodes (24): approve_health_education_content(), clear_rejected_health_education_contents(), create_health_education_content(), create_health_education_source_rule(), delete_health_education_content(), delete_health_education_search_query_state(), delete_health_education_source_rule(), execute_health_education_graph_ingest_job_cypher() (+16 more)

### Community 31 - "skill edit / skills"
Cohesion: 0.09
Nodes (31): Claude Skill ZIP（技能編輯）, collectFormPayload, 技能執行策略, fillExecutionPolicy, generatePayloadFromSchema, 技能輸入 JSON Schema, load（技能設定）, loadHistory (+23 more)

### Community 32 - "renal care nurse"
Cohesion: 0.10
Nodes (28): AI 智慧照護, bootstrap, Context+Evidence, ensureDataForCurrentTab, ensureNursePagePermission, getFollowUpEvidence, handleLineConsoleAction, inferLineExperienceStage (+20 more)

### Community 33 - "functions admin /   init  "
Cohesion: 0.16
Nodes (13): create_from_claude_skill_zip(), create_function(), delete_function(), get_function(), import_claude_skill(), import_claude_skill_zip(), list_functions(), list_selectable_functions() (+5 more)

### Community 34 - "spec003 integration tests / chat"
Cohesion: 0.10
Nodes (10): _default_cost_table(), _estimate_cost_usd(), _load_cost_table_from_settings(), _normalize_usage_payload(), _resolve_price_rates(), _to_float_or_none(), _to_int_or_none(), TestFunctionsApi (+2 more)

### Community 35 - "mcps admin / rbac"
Cohesion: 0.21
Nodes (15): create_mcp(), delete_mcp(), delete_mcp_tests(), discover_mcp_schema(), discover_mcp_schema_preview(), _discover_schema_from_config(), get_mcp(), import_mcpservers() (+7 more)

### Community 36 - "spec003 integration tests"
Cohesion: 0.11
Nodes (4): TestRouterAndLlmTurn, fake_stream_complete_async(), fake_call_tool_async(), fake_prepare_integrations()

### Community 37 - "rag tests / chat agent rag routing tests"
Cohesion: 0.11
Nodes (12): _build_dataset_execute_permission_keys(), _dataset_collection_name(), _filter_datasets_by_user_permissions(), _global_collection_name(), _private_collection_name(), RagDataset, test_chat_rag_capability_prompt_uses_selected_dataset_context(), _fake_stream_complete_async() (+4 more)

### Community 38 - "  init   / agent llm config api tests"
Cohesion: 0.17
Nodes (14): AccessAuditLog, Conversation, MCPConnection, SkillEntry, WebSearchExecutionLog, SkillExecutionResult, test_agent_integrations_get_contract_fields(), test_agent_integrations_put_contract_fields() (+6 more)

### Community 40 - "main.js"
Cohesion: 0.12
Nodes (19): api, auth, escapeHtml(), formatCostUsd(), formatNumberShort(), getCapabilities(), getLegacyPermissionsByRole(), getMyCostUsage() (+11 more)

### Community 41 - "users / user edit"
Cohesion: 0.11
Nodes (24): getDefaultRoleId, loadRoles（單一角色編輯）, loadUser, 編輯使用者角色, renderRoleOptions, 內建使用者角色代碼, 使用者單一角色綁定, buildUserAccessTreeData (+16 more)

### Community 43 - "skill interaction service / skill interaction service tests"
Cohesion: 0.19
Nodes (5): SkillInteraction, InteractionPrepareResult, SkillInteractionService, test_prepare_start_and_finalize_ui(), test_prepare_submit_expired_interaction()

### Community 44 - "open meteo / llm client"
Cohesion: 0.13
Nodes (3): get_weather(), _resolve_weather_text(), temp_env()

### Community 46 - "qdrant service / qdrant service tests"
Cohesion: 0.12
Nodes (7): _is_collection_not_found_error(), QdrantService, _BrokenClient, _MissingCollectionClient, test_get_collection_vector_size_collection_missing_logs_info_only(), _capture_warning(), test_get_collection_vector_size_unexpected_error_keeps_warning()

### Community 47 - "agents tests"
Cohesion: 0.09
Nodes (5): TestAgentsCreate, TestAgentsDelete, TestAgentsGet, TestAgentsList, TestAgentsUpdate

### Community 48 - "20260803 0010 drop users role column / 20260803 0008 seed system access roles"
Cohesion: 0.19
Nodes (13): _table_exists(), upgrade(), _column_exists(), downgrade(), _table_exists(), upgrade(), _column_exists(), downgrade() (+5 more)

### Community 49 - "multi agent orchestrator tests / chat"
Cohesion: 0.13
Nodes (7): _build_execution_waves(), _multi_agent_orchestrator(), _run_subtask_stream(), _synthesize_and_evaluate(), MultiAgentTask, _make_task(), TestBuildExecutionWaves

### Community 50 - "logs tests / logs"
Cohesion: 0.12
Nodes (7): _read_runtime_log_tail(), _scan_log_prefix(), Log, test_runtime_log_keeps_first_line_when_byte_limit_starts_on_boundary(), test_runtime_log_preserves_file_numbers_when_byte_limit_cuts_a_line(), TestLogGet, TestLogsList

### Community 51 - "chat attachment service / chat attachments api tests"
Cohesion: 0.15
Nodes (5): ChatAttachment, AttachmentMarkdown, ChatAttachmentService, test_chat_attachment_upload_list_and_get(), test_invoke_tool_auto_includes_conversation_attachments()

### Community 54 - "dashboard health service / dashboard health service tests"
Cohesion: 0.15
Nodes (11): get_dashboard_dependency_statuses(), _probe_celery_beat(), _probe_celery_worker(), _probe_dependency_statuses(), _probe_laya(), _probe_neo4j(), _resolve_status(), test_configured_neo4j_is_probed() (+3 more)

### Community 55 - "rag"
Cohesion: 0.20
Nodes (16): _acquire_pdf_docling_lock(), _embed_texts_for_indexing(), _extract_pdf_text_with_docling(), _index_dataset_chunks(), _flush_batch(), _index_document_chunks(), _flush_batch(), _release_pdf_docling_lock() (+8 more)

### Community 56 - "renal care api tests /   init  "
Cohesion: 0.19
Nodes (15): LineMessage, _create_demo_patient(), test_create_monitoring_record_and_follow_up(), test_diabetic_monitoring_requires_glucose(), test_monitoring_backfill_api_creates_records_from_split_messages(), test_monitoring_compliance_and_dispatch_reminder(), test_monitoring_compliance_marks_unverified_line_user_id_as_unbound_when_phone_missing(), test_monitoring_compliance_uses_active_session_binding_when_patient_line_user_missing() (+7 more)

### Community 57 - "renal monitoring service / health education api tests"
Cohesion: 0.21
Nodes (6): RenalPatient, RenalMonitoringService, _create_patient(), test_health_education_scheduler_rotate_mode_emits_empty_pool_alert(), test_health_education_send_now_and_logs(), test_health_education_send_now_uses_active_bound_session_when_patient_line_user_missing()

### Community 59 - "secrets"
Cohesion: 0.14
Nodes (7): AWSSecretsProvider, EnvSecretsProvider, GCPSecretsProvider, get_secrets_provider(), K8sSecretsProvider, SecretsProvider, VaultSecretsProvider

### Community 60 - "chat / chat skill intent overlap tests"
Cohesion: 0.18
Nodes (11): _detect_intent_skill_name(), _extract_overlap_candidate_tokens(), _extract_skill_intent_tokens(), _find_best_skill_name(), _has_meaningful_skill_overlap(), _load_skill_intent_ambiguous_tokens(), _make_skill(), test_find_best_skill_name_returns_none_when_only_ambiguous_overlap() (+3 more)

### Community 61 - ".eslintrc"
Cohesion: 0.11
Nodes (17): env, browser, es2022, node, extends, ignorePatterns, parserOptions, ecmaVersion (+9 more)

### Community 62 - "patient auth line"
Cohesion: 0.29
Nodes (13): _build_education_recommendations(), _build_today_tasks_payload(), _extract_latest_pulse(), _format_bp(), get_patient_portal_dashboard(), get_patient_portal_summary(), list_patient_portal_monitoring_records(), login_patient_magic_link() (+5 more)

### Community 63 - "scheduler tasks"
Cohesion: 0.31
Nodes (11): create_scheduler_task(), create_scheduler_template(), delete_scheduler_task(), delete_scheduler_template(), list_scheduler_task_runs(), list_scheduler_tasks(), list_scheduler_templates(), _require_scheduler_permission() (+3 more)

### Community 64 - "cost usage api tests /   init  "
Cohesion: 0.19
Nodes (4): LlmTurn, MultiAgentSession, _create_turn(), TestCostUsageApi

### Community 65 - "20260909 0024 add inactive to line session status enum / skill ui"
Cohesion: 0.15
Nodes (7): downgrade(), _is_postgresql(), upgrade(), _append_token_to_relative_assets(), serve_skill_ui_asset(), _extract_skill_md_fixed_fields(), _extract_yaml_scalar()

### Community 66 - "cost usage"
Cohesion: 0.27
Nodes (9): get_admin_cost_alerts(), get_admin_cost_breakdown(), get_admin_cost_overview(), get_admin_cost_policies(), get_my_cost_usage(), post_admin_cost_alerts_evaluate(), put_admin_cost_policies(), _resolve_month_window() (+1 more)

### Community 67 - "monitoring compliance"
Cohesion: 0.32
Nodes (10): dispatch_monitoring_reminders(), get_daily_monitoring_compliance(), get_monitoring_reminder_logs(), list_monitoring_backfill_runs(), list_monitoring_reminder_policies(), _parse_backfill_date_range(), _parse_target_date(), _require_monitoring_permission() (+2 more)

### Community 68 - "rag tests / rag"
Cohesion: 0.16
Nodes (5): _dataset_progress_dir(), _dataset_progress_dir_by_dataset_id(), _dataset_progress_file_path(), _pdf_docling_lock_path(), TestRagBackgroundProgressFailure

### Community 70 - "skill ui token service / skill ui token service tests"
Cohesion: 0.31
Nodes (10): _verify_line_signature(), create_skill_ui_token(), _encode_token(), _sign(), _urlsafe_b64decode(), _urlsafe_b64encode(), _urlsafe_b64encode_bytes(), verify_skill_ui_token() (+2 more)

### Community 71 - "rag"
Cohesion: 0.25
Nodes (9): _dataset_upload_dir(), delete_dataset_document(), _display_name_from_stored_key(), _is_process_alive(), list_dataset_documents(), open_dataset_document(), open_dataset_document_preview(), _parse_dataset_file_key() (+1 more)

### Community 72 - "renal dashboard"
Cohesion: 0.33
Nodes (11): bootstrap_renal_demo_data(), _build_follow_up_source_snapshot(), _build_session_progress_percent(), _find_latest_session_event(), _format_bp(), get_renal_follow_ups(), get_renal_patients(), get_renal_summary() (+3 more)

### Community 74 - "auth tests"
Cohesion: 0.13
Nodes (3): TestAuthLogin, TestAuthMe, TestAuthRegister

### Community 75 - "multi agent orchestrator tests"
Cohesion: 0.15
Nodes (4): TestSingleAgentRegression, _fake_stream(), _fake_stream(), _fake_stream()

### Community 76 - "users tests"
Cohesion: 0.13
Nodes (4): TestUserDelete, TestUserProfileUpdate, TestUserRoleUpdate, TestUsersList

### Community 77 - "renal care patient"
Cohesion: 0.17
Nodes (13): bootstrap（病患工作台）, buildEducationCard, buildTaskRows, 透析會次摘要, 個人化衛教推薦, loadPatientData, 非診斷性健康摘要, 病患健康摘要 (+5 more)

### Community 78 - "line integration"
Cohesion: 0.23
Nodes (10): _build_graphrag_reply(), line_webhook(), list_line_sessions(), _push_line_message(), _reply_line_message(), _run_agent_reply(), _send_line_message_with_fallback(), send_line_session_message() (+2 more)

### Community 79 - "rag / rag tests"
Cohesion: 0.27
Nodes (9): _acquire_dispatch_lock(), _dispatch_index_jobs_once(), _enqueue_index_job(), _index_queue_dir(), _index_queue_lock_path(), _mark_job_failed(), _read_progress_file(), _release_dispatch_lock() (+1 more)

### Community 80 - "renal care / renal dashboard"
Cohesion: 0.30
Nodes (12): _build_patient_status_payload(), _build_patient_tags(), DialysisEvent, DialysisSession, FollowUpCase, HealthEducationDeliveryLog, HealthEducationSourceRule, MonitoringRecord (+4 more)

### Community 82 - "scheduler management / reminder schedule"
Cohesion: 0.18
Nodes (14): 提醒派送紀錄, dispatchManually, loadLogs, 腎友提醒, 腎友提醒手動派送, renderLogs, Crontab 任務, loadTemplates (+6 more)

### Community 83 - "20260905 0021 renal care poc tables / 20260917 0029 health education source rules"
Cohesion: 0.23
Nodes (8): downgrade(), _id_type(), _table_exists(), upgrade(), downgrade(), _id_type(), _table_exists(), upgrade()

### Community 84 - "rag / rag tests"
Cohesion: 0.23
Nodes (9): _build_chunks_for_indexing(), _dispatch_index_jobs_safely(), _ensure_embedding_ready_for_indexing(), _ensure_qdrant_ready_for_indexing(), _persist_upload_to_path(), _safe_filename(), upload_dataset_document(), upload_document() (+1 more)

### Community 85 - "schema catalog / graph ingest service"
Cohesion: 0.41
Nodes (8): load_backend_prompt(), get_allowed_node_labels(), get_allowed_relation_types(), _load_graph_schema_catalog(), render_ingest_allowed_label_lines(), render_ingest_allowed_relation_types(), render_text_to_cypher_node_schema_lines(), render_text_to_cypher_relation_schema_lines()

### Community 87 - "renal patients"
Cohesion: 0.32
Nodes (6): create_renal(), delete_renal(), _has_any_permission(), list_renals(), _require_renal_permission(), update_renal()

### Community 88 - "users"
Cohesion: 0.32
Nodes (5): create_user(), list_users(), _role_for_response(), update_user_profile(), update_user_role()

### Community 90 - "chat"
Cohesion: 0.22
Nodes (6): _build_recent_history_context(), _build_short_term_history_context(), _sanitize_text(), _estimate_token_count(), _sanitize(), _strip_tool_protocol_text()

### Community 94 - "mcp tests"
Cohesion: 0.20
Nodes (3): TestMCPConnect, TestMCPServers, TestMCPTools

### Community 95 - "scheduler management"
Cohesion: 0.22
Nodes (10): 已核准衛教內容, buildCronExpressionFromSelectors, 五欄 Crontab 表達式, fillCronSelectorsFromExpression, 衛教固定單篇派送, health_education_dispatch 排程執行器, loadApprovedHealthContents, 衛教自動輪替與冷卻天數 (+2 more)

### Community 96 - "20260701 0006 conversation fk cascade"
Cohesion: 0.47
Nodes (7): _column_exists(), downgrade(), _drop_fk_if_exists(), _find_conversation_fk(), _is_fk_ondelete_cascade(), _table_exists(), upgrade()

### Community 99 - "reminder schedule / scheduler management"
Cohesion: 0.25
Nodes (9): getPolicyEditorText, initializePage（腎友提醒）, loadPolicies, normalizeReminderTemplateText, 早晚提醒政策, renderPolicyList, savePolicy, 提醒與補寫排程時間 (+1 more)

### Community 100 - "renals"
Cohesion: 0.31
Nodes (9): buildFormPayload, confirmDelete, loadItems, openEditModal, 腎友管理, 腎友主檔, 腎友查詢與停用資料篩選, renderList（腎友主檔） (+1 more)

### Community 101 - "20260324 0001 spec003 schema"
Cohesion: 0.54
Nodes (7): _column_exists(), _column_type_name(), downgrade(), _fk_exists(), _is_uuid_column(), _table_exists(), upgrade()

### Community 103 - "agent llm / create agent"
Cohesion: 0.25
Nodes (8): dyagent 首頁與代理者操作導航, 代理者清單與類別相容轉換, 雲端與地端 LLM 設定表單, LLM 連線測試與 soft／hard 健康檢查, 代理者建立表單與 POST /agents 查詢參數契約, 建立表單的 master 強制啟用, 代理者載入、更新與刪除, 編輯表單的 master 強制啟用

### Community 104 - "20260826 0014 tool exec policy audit"
Cohesion: 0.52
Nodes (5): _column_exists(), downgrade(), _id_type(), _table_exists(), upgrade()

### Community 105 - "20260915 0027 scheduler templates and executors"
Cohesion: 0.52
Nodes (5): _column_exists(), downgrade(), _id_type(), _table_exists(), upgrade()

### Community 106 - "rag tests /   init  "
Cohesion: 0.29
Nodes (3): Document, TestRAGDocumentDelete, TestRAGDocuments

### Community 108 - "mcp edit / functions"
Cohesion: 0.29
Nodes (7): Function Profiles 管理, Function Profile 執行策略, MCP 連線設定、測試與歷史紀錄, MCP 執行策略, 從 MCP JSON Schema 產生本機測試表單, MCP 連線清單與健康檢查, mcpServers JSON 批次匯入

### Community 109 - "scheduler management"
Cohesion: 0.38
Nodes (7): buildTaskAlertBadge, 衛教排程空轉告警, loadTaskAlerts, loadTasks, renderTasks, showTaskRuns, 任務最近執行紀錄

### Community 110 - "20260328 0002 multi agent session task"
Cohesion: 0.60
Nodes (4): downgrade(), _enum_exists(), _table_exists(), upgrade()

### Community 111 - "20260404 0003 agent class enabled"
Cohesion: 0.73
Nodes (5): _column_exists(), downgrade(), _enum_exists(), _table_exists(), upgrade()

### Community 112 - "20260517 0005 chat attachments"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 113 - "20260731 0007 access control tables"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 114 - "20260807 0011 group permission bindings"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 115 - "20260826 0015 tool exec confirmation tokens"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 116 - "20260830 0017 llm cost policies alerts"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 117 - "20260902 0020 line channel sessions messages"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 118 - "20260907 0023 line session auto binding"
Cohesion: 0.53
Nodes (4): _column_exists(), downgrade(), _id_type(), upgrade()

### Community 119 - "20260910 0025 monitoring reminder tables"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 120 - "20260914 0026 scheduled tasks tables"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 121 - "20260916 0028 health education tables"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 122 - "20261013 0030 graph ingest jobs"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 123 - "20261016 0031 web search query states"
Cohesion: 0.53
Nodes (4): downgrade(), _id_type(), _table_exists(), upgrade()

### Community 124 - "text to cypher system prompt template / graph ingest extract prompt"
Cohesion: 0.33
Nodes (5): 內嵌 Schema 的透析衛教圖譜抽取提示詞, 目錄驅動的衛教圖譜抽取模板, 目錄驅動的唯讀 Cypher 查詢模板, GraphRAG 圖譜 Schema 目錄, 內嵌 Schema 的透析意圖分析與 Cypher 提示詞

### Community 127 - "env"
Cohesion: 0.60
Nodes (3): _database_url(), run_migrations_offline(), run_migrations_online()

### Community 128 - "20260327 0001 add references to function profiles"
Cohesion: 0.80
Nodes (4): _column_exists(), downgrade(), _table_exists(), upgrade()

### Community 129 - "20260328 0001 phase5 openai claude compat"
Cohesion: 0.80
Nodes (4): _column_exists(), downgrade(), _table_exists(), upgrade()

### Community 130 - "20260408 0004 skill command"
Cohesion: 0.80
Nodes (4): _column_exists(), downgrade(), _table_exists(), upgrade()

### Community 131 - "20260814 0013 agent class private"
Cohesion: 0.60
Nodes (3): _enum_exists(), _enum_value_exists(), upgrade()

### Community 132 - "20260830 0016 llm turn indexes"
Cohesion: 0.80
Nodes (4): downgrade(), _index_exists(), _table_exists(), upgrade()

### Community 135 - "20260803 0009 drop legacy roles table"
Cohesion: 0.83
Nodes (3): downgrade(), _table_exists(), upgrade()

### Community 136 - "20260807 0012 add users enabled"
Cohesion: 0.83
Nodes (3): _column_exists(), downgrade(), upgrade()

### Community 140 - "rbac"
Cohesion: 0.50
Nodes (3): _extract_session(), decorator(), wrapper()

### Community 141 - "graph ingest from approved content tests"
Cohesion: 0.83
Nodes (3): _ensure_graph_ingest_tables(), test_approved_content_ingest_success(), test_approved_content_ingest_validation_failure_moves_review_queue()

### Community 142 - "health reminder / health source rules"
Cohesion: 0.50
Nodes (4): 衛教文章圖譜入庫工作與 Cypher 計畫, 衛教文章審核、排程與發送紀錄, 可續跑或重設進度的 MCP 衛教文章搜尋匯入, 衛教搜尋來源規則維護

### Community 145 - "login / register"
Cohesion: 0.67
Nodes (3): 電子郵件與密碼登入, 依使用者權限導向預設頁面, 帳號註冊與密碼確認

### Community 146 - "rag datasets"
Cohesion: 0.67
Nodes (3): 公有與代理者私有 RAG 資料集, RAG 資料集查詢測試與來源片段, RAG 文件上傳與索引進度輪詢

### Community 147 - "reminder schedule"
Cohesion: 1.00
Nodes (3): 每日監測回報合規, loadCompliance, renderCompliance

## Knowledge Gaps
- **84 isolated node(s):** `LINE 加入用 QR 碼（小尺寸）`, `LINE 加入用 QR 碼（中尺寸）`, `LINE 加入用 QR 碼（大尺寸）`, `getSelectedBindingValues`, `buildUserAccessTreeData` (+79 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 671 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **50 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `access control / line integration` to `health education service /   init  `, `errors / admin dashboard`, `agents / rag`, `chat / events`, `scheduler task service / scheduler tasks api tests`, `cost usage service /   init  `, `access control tests / private agent access tests`, `mcp`, `chat / chat router`, `skills admin`, `mcp client / mcp`, `conftest / auth`, `line integration /   init  `, `config / tasks`, `rag / rag vectorizer`, `health education`, `functions admin /   init  `, `mcps admin / rbac`, `  init   / agent llm config api tests`, `open meteo / llm client`, `multi agent orchestrator tests / chat`, `access control service`, `patient auth line`, `scheduler tasks`, `cost usage`, `monitoring compliance`, `rag`, `renal dashboard`, `auth tests`, `line integration`, `rag / rag tests`, `renal patients`, `users`?**
  _High betweenness centrality (0.121) - this node is a cross-community bridge._
- **What connects `LINE 加入用 QR 碼（小尺寸）`, `LINE 加入用 QR 碼（中尺寸）`, `LINE 加入用 QR 碼（大尺寸）` to the rest of the system?**
  _84 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `health education service /   init  ` be split into smaller, more focused modules?**
  _Cohesion score 0.06138841078600115 - nodes in this community are weakly interconnected._
- **Why does `ChatRouter` connect `chat router / chat router skill mode tests` to `health education service /   init  `, `spec003 integration tests / chat`, `agents / rag`, `chat / events`, `graph ingest service / llm client`, `chat router`, `spec003 integration tests`, `skill interaction service / skill interaction service tests`, `chat / chat router`, `open meteo / llm client`, `line integration`, `mcp client / mcp`, `chat router / memory service`, `tool policy service / tool policy service tests`, `line integration /   init  `, `chat router`, `permission service / chat router`, `react synthesis / react synthesis tests`?**
  _High betweenness centrality (0.070) - this node is a cross-community bridge._
- **Should `chat tests / answer assembler service` be split into smaller, more focused modules?**
  _Cohesion score 0.0728395061728395 - nodes in this community are weakly interconnected._
- **Why does `validation_error()` connect `access control / line integration` to `health education service /   init  `, `errors / admin dashboard`, `agents / rag`, `chat / events`, `graph ingest service / llm client`, `scheduler task service / scheduler tasks api tests`, `chat / chat router`, `skills admin`, `conftest / auth`, `line integration /   init  `, `config / tasks`, `rag / rag vectorizer`, `functions admin /   init  `, `mcps admin / rbac`, `monitoring reminder service`, `open meteo / llm client`, `monitoring backfill service`, `line onboarding service`, `renal monitoring service / health education api tests`, `20260909 0024 add inactive to line session status enum / skill ui`, `cost usage`, `monitoring compliance`, `patient portal auth service`, `rag`, `line integration`, `schema catalog / graph ingest service`, `renal dialysis service`, `renal patients`, `users`, `neo4j client`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Should `errors / admin dashboard` be split into smaller, more focused modules?**
  _Cohesion score 0.06800804828973843 - nodes in this community are weakly interconnected._

## Scope and coverage

- Scope: `backend/` and `frontend/` only.
- Semantic subagent token usage was not reported by this harness; zero is not a measured cost.
