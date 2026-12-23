from datetime import date
from decimal import Decimal

import pytest

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError
)
from app.services.exam_results_rules import (
    ExamAttempt,
    ExamResultRuleContext,
    QuyTacChiSuaXoaLanThiCuoi,
    QuyTacDaHocXongMon,
    QuyTacDiemThi,
    QuyTacNgayThiSauLanTruoc,
    QuyTacSoLanThiLienTiep,
    QuyTacThiLaiDuoiNam
)


def _context(
        operation="create",
        attempt=1,
        score=Decimal("8.50"),
        exam_date=date(2026, 6, 1),
        existing_attempts=(),
        subject_completed=True
):
    return ExamResultRuleContext(
        operation=operation,
        student_id="HV001",
        subject_id="MH001",
        attempt=attempt,
        exam_date=exam_date,
        score=score,
        existing_attempts=tuple(existing_attempts),
        subject_completed=subject_completed
    )


def test_score_rule_accepts_valid_score_and_rejects_out_of_range_or_precision():
    rule = QuyTacDiemThi()
    rule.validate(_context(score=Decimal("10.00")))

    for score in (Decimal("-0.01"), Decimal("10.01"), Decimal("8.125")):
        with pytest.raises(InvalidInputError):
            rule.validate(_context(score=score))


def test_attempt_sequence_rule_accepts_next_attempt_and_rejects_gaps_and_duplicates():
    rule = QuyTacSoLanThiLienTiep()
    first_attempt = ExamAttempt(1, date(2026, 1, 1), Decimal("4.00"))
    rule.validate(_context(attempt=2, existing_attempts=(first_attempt,)))

    with pytest.raises(InvalidInputError):
        rule.validate(_context(attempt=3, existing_attempts=(first_attempt,)))
    with pytest.raises(InvalidInputError):
        rule.validate(
            _context(
                attempt=4,
                existing_attempts=(
                    first_attempt,
                    ExamAttempt(2, date(2026, 2, 1), Decimal("4.00")),
                    ExamAttempt(3, date(2026, 3, 1), Decimal("4.00"))
                )
            )
        )
    with pytest.raises(DuplicateResourceError):
        rule.validate(_context(attempt=1, existing_attempts=(first_attempt,)))


def test_completed_subject_rule_accepts_completed_class_and_rejects_incomplete():
    rule = QuyTacDaHocXongMon()
    rule.validate(_context(subject_completed=True))

    with pytest.raises(InvalidInputError):
        rule.validate(_context(subject_completed=False))


def test_retake_rule_requires_previous_score_below_five():
    rule = QuyTacThiLaiDuoiNam()
    previous_attempt = ExamAttempt(1, date(2026, 1, 1), Decimal("4.99"))
    rule.validate(_context(attempt=2, existing_attempts=(previous_attempt,)))

    passed_attempt = ExamAttempt(1, date(2026, 1, 1), Decimal("5.00"))
    with pytest.raises(InvalidInputError):
        rule.validate(_context(attempt=2, existing_attempts=(passed_attempt,)))


def test_later_date_rule_accepts_later_day_and_rejects_same_or_earlier_day():
    rule = QuyTacNgayThiSauLanTruoc()
    previous_attempt = ExamAttempt(1, date(2026, 1, 1), Decimal("4.00"))
    rule.validate(
        _context(
            attempt=2,
            existing_attempts=(previous_attempt,),
            exam_date=date(2026, 1, 2)
        )
    )

    for exam_date in (date(2026, 1, 1), date(2025, 12, 31)):
        with pytest.raises(InvalidInputError):
            rule.validate(
                _context(
                    attempt=2,
                    existing_attempts=(previous_attempt,),
                    exam_date=exam_date
                )
            )


@pytest.mark.parametrize("operation", ["update", "delete"])
def test_latest_attempt_rule_accepts_latest_and_rejects_earlier(operation):
    rule = QuyTacChiSuaXoaLanThiCuoi()
    attempts = (
        ExamAttempt(1, date(2026, 1, 1), Decimal("4.00")),
        ExamAttempt(2, date(2026, 2, 1), Decimal("7.00"))
    )
    rule.validate(_context(operation=operation, attempt=2, existing_attempts=attempts))

    with pytest.raises(ResourceConflictError):
        rule.validate(_context(operation=operation, attempt=1, existing_attempts=attempts))
