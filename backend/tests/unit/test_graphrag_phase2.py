from __future__ import annotations

from datetime import datetime, timedelta

from src.models import MonitoringRecord, RenalPatient
from src.services.graphrag.answer_assembler_service import AnswerAssemblerService
from src.services.graphrag.guardrails_service import GuardrailsService
from src.services.graphrag.models import (
    GraphQueryResult,
    GraphQueryTrace,
    GuardrailDecision,
    IntentAnalysis,
    PatientContextSummary,
)
from src.services.graphrag.patient_context_service import PatientContextService


def test_patient_context_service_builds_recent_summary(db) -> None:
    patient = RenalPatient(
        patient_code='P500',
        display_name='王測試',
        line_user_id='U_CTX_500',
        is_diabetic=True,
        enabled=True,
    )
    db.add(patient)
    db.flush()

    db.add(
        MonitoringRecord(
            patient_id=patient.id,
            record_type='MORNING',
            recorded_at=datetime.now() - timedelta(days=1),
            submitted_by_role='PATIENT',
            measurements={'weight_kg': 68.0, 'blood_glucose_mg_dl': 185},
            record_status='SAVED',
        )
    )
    db.add(
        MonitoringRecord(
            patient_id=patient.id,
            record_type='EVENING',
            recorded_at=datetime.now(),
            submitted_by_role='PATIENT',
            measurements={'weight_kg': 71.2},
            record_status='SAVED',
        )
    )
    db.commit()

    service = PatientContextService()
    context = service.build_context(db=db, line_user_id='U_CTX_500')

    assert context.display_name == '王測試'
    assert context.is_diabetic is True
    assert context.recent_weight_kg == 71.2
    assert context.two_day_weight_change_kg == 3.2
    assert context.has_recent_monitoring is True


def test_guardrails_service_blocks_red_flag() -> None:
    service = GuardrailsService()
    decision = service.evaluate(
        user_query='廔管沒有震動怎麼辦',
        graph_query_result=GraphQueryResult(
            trace=GraphQueryTrace(ok=True, intent_analysis=IntentAnalysis(is_red_flag=True, urgency_level='立即就醫')),
            rows=[{'advice': '請立即處置'}],
        ),
        patient_context=PatientContextSummary(),
    )

    assert decision.blocked is True
    assert decision.reason_code == 'red_flag_detected'


def test_guardrails_service_marks_evidence_insufficient() -> None:
    service = GuardrailsService()
    decision = service.evaluate(
        user_query='洗腎可以吃什麼水果',
        graph_query_result=GraphQueryResult(
            trace=GraphQueryTrace(ok=True, intent_analysis=IntentAnalysis(is_red_flag=False)),
            rows=[],
        ),
        patient_context=PatientContextSummary(),
    )

    assert decision.blocked is False
    assert decision.reason_code == 'evidence_insufficient'


def test_answer_assembler_includes_patient_context(monkeypatch) -> None:
    service = AnswerAssemblerService()
    monkeypatch.setattr(service, '_compose_answer_with_llm', lambda **_kwargs: '')
    answer_text = service.compose_answer(
        user_query='洗腎可以吃香蕉嗎',
        graph_query_result=GraphQueryResult(
            trace=GraphQueryTrace(ok=True, intent_analysis=IntentAnalysis()),
            rows=[{'advice': '香蕉請少量分次攝取。'}],
        ),
        patient_context=PatientContextSummary(
            display_name='王測試',
            is_diabetic=True,
            recent_glucose_mg_dl=210,
            two_day_weight_change_kg=3.1,
            has_recent_monitoring=True,
        ),
        guardrail_decision=GuardrailDecision(blocked=False, risk_level='high', guidance_text='建議儘速回診。'),
    )

    assert '香蕉請少量分次攝取' in answer_text
    assert '王測試' in answer_text
    assert '血糖約 210 mg/dL' in answer_text
    assert '建議儘速回診' in answer_text


def test_answer_assembler_uses_llm_output_when_available(monkeypatch) -> None:
    service = AnswerAssemblerService()
    monkeypatch.setattr(service, '_compose_answer_with_llm', lambda **_kwargs: '這是 LLM 產生的最終回覆。')

    answer_text = service.compose_answer(
        user_query='我最近很累怎麼辦',
        graph_query_result=GraphQueryResult(
            trace=GraphQueryTrace(ok=True, intent_analysis=IntentAnalysis()),
            rows=[{'advice': '先檢查透析間體重增加與鉀離子攝取。'}],
        ),
        patient_context=PatientContextSummary(display_name='王測試', has_recent_monitoring=True),
        guardrail_decision=GuardrailDecision(blocked=False, risk_level='normal'),
    )

    assert answer_text == '這是 LLM 產生的最終回覆。'
