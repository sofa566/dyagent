from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from src.core.logging import get_logger
from src.models import DialysisSession, FollowUpCase, MonitoringRecord, RenalPatient
from src.services.graphrag.models import PatientContextSummary

logger = get_logger(__name__)


class PatientContextService:
    # 目的：組裝腎友回答所需的病患個人化上下文。
    # 為什麼：同一問題需依病史與近期狀態呈現不同風險提醒與建議。

    def build_context(
        self,
        *,
        db: Session,
        patient_id: str | None = None,
        line_user_id: str | None = None,
    ) -> PatientContextSummary:
        # 目的：根據病患或 LINE 身分組裝病患摘要。
        # 為什麼：LINE 與 Web 路徑提供的識別來源不同，需集中在同一解析流程。
        logger.info(
            'graphrag.patient_context.start',
            has_patient_id=bool(str(patient_id or '').strip()),
            has_line_user_id=bool(str(line_user_id or '').strip()),
        )
        patient = self._resolve_patient(db=db, patient_id=patient_id, line_user_id=line_user_id)
        if patient is None:
            logger.info('graphrag.patient_context.patient_not_found')
            return PatientContextSummary()

        latest_monitoring_rows = self._list_recent_monitoring(db=db, patient_id=str(patient.id))
        latest_monitoring_row = latest_monitoring_rows[0] if latest_monitoring_rows else None
        latest_measurements = latest_monitoring_row.measurements if latest_monitoring_row is not None else {}
        latest_weight = self._safe_float((latest_measurements or {}).get('weight_kg'))
        latest_glucose = self._safe_int((latest_measurements or {}).get('blood_glucose_mg_dl'))

        two_day_weight_change = self._calculate_two_day_weight_change(latest_monitoring_rows=latest_monitoring_rows)
        latest_dialysis_row = self._get_latest_dialysis_session(db=db, patient_id=str(patient.id))
        open_follow_up_count = self._count_open_follow_up_cases(db=db, patient_id=str(patient.id))

        context_summary = PatientContextSummary(
            patient_id=str(patient.id),
            patient_code=str(patient.patient_code or ''),
            display_name=str(patient.display_name or ''),
            is_diabetic=bool(getattr(patient, 'is_diabetic', False)),
            diagnosis=str(getattr(patient, 'diagnosis', '') or '') or None,
            med_history=str(getattr(patient, 'med_history', '') or '') or None,
            dry_weight_kg=self._safe_float(getattr(patient, 'dry_weight_kg', None)),
            recent_weight_kg=latest_weight,
            recent_glucose_mg_dl=latest_glucose,
            two_day_weight_change_kg=two_day_weight_change,
            latest_dialysis_date=latest_dialysis_row.dialysis_date.isoformat() if latest_dialysis_row is not None else None,
            latest_dialysis_status=str(getattr(latest_dialysis_row, 'completion_status', '') or '') or None,
            open_follow_up_count=open_follow_up_count,
            has_recent_monitoring=latest_monitoring_row is not None,
        )
        logger.info(
            'graphrag.patient_context.done',
            patient_code=str(context_summary.patient_code or ''),
            is_diabetic=bool(context_summary.is_diabetic),
            has_recent_monitoring=bool(context_summary.has_recent_monitoring),
            two_day_weight_change_kg=context_summary.two_day_weight_change_kg,
            open_follow_up_count=int(context_summary.open_follow_up_count or 0),
        )
        return context_summary

    def _resolve_patient(self, *, db: Session, patient_id: str | None, line_user_id: str | None) -> RenalPatient | None:
        normalized_patient_id = str(patient_id or '').strip()
        if normalized_patient_id:
            return db.query(RenalPatient).filter(RenalPatient.id == normalized_patient_id).first()

        normalized_line_user_id = str(line_user_id or '').strip()
        if normalized_line_user_id:
            return db.query(RenalPatient).filter(RenalPatient.line_user_id == normalized_line_user_id).first()
        return None

    def _list_recent_monitoring(self, *, db: Session, patient_id: str) -> list[MonitoringRecord]:
        # 目的：抓取近兩日監測資料供風險趨勢判斷。
        # 為什麼：體重短期變化與最新量測是腎友風險分層的核心訊號。
        lookback_days = 2
        start_time = datetime.now() - timedelta(days=lookback_days)
        return (
            db.query(MonitoringRecord)
            .filter(
                MonitoringRecord.patient_id == patient_id,
                MonitoringRecord.record_status == 'SAVED',
                MonitoringRecord.recorded_at >= start_time,
            )
            .order_by(MonitoringRecord.recorded_at.desc())
            .limit(8)
            .all()
        )

    def _calculate_two_day_weight_change(self, *, latest_monitoring_rows: list[MonitoringRecord]) -> float | None:
        # 目的：計算近兩日體重變化量。
        # 為什麼：短時間體重快速上升是體液負荷風險的早期徵兆。
        weights: list[float] = []
        for row in latest_monitoring_rows:
            measurements = row.measurements if isinstance(row.measurements, dict) else {}
            weight_value = self._safe_float(measurements.get('weight_kg'))
            if weight_value is not None:
                weights.append(weight_value)
        if len(weights) < 2:
            return None
        return round(weights[0] - weights[-1], 2)

    def _get_latest_dialysis_session(self, *, db: Session, patient_id: str) -> DialysisSession | None:
        return (
            db.query(DialysisSession)
            .filter(DialysisSession.patient_id == patient_id)
            .order_by(DialysisSession.dialysis_date.desc(), DialysisSession.created_at.desc())
            .first()
        )

    def _count_open_follow_up_cases(self, *, db: Session, patient_id: str) -> int:
        return int(
            db.query(FollowUpCase)
            .filter(
                FollowUpCase.patient_id == patient_id,
                FollowUpCase.status.in_(['OPEN', 'IN_PROGRESS']),
            )
            .count()
        )

    def _safe_float(self, value) -> float | None:
        if value is None:
            return None
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except Exception:
            return None

    def _safe_int(self, value) -> int | None:
        if value is None:
            return None
        try:
            return int(value)
        except Exception:
            return None


patient_context_service = PatientContextService()
