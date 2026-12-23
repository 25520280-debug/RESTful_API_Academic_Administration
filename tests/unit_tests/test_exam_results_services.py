from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.core.exceptions import InvalidInputError, ResourceConflictError
from app.repositories import exam_results_queries
from app.schemas.exam_results_schemas import ExamResultCreate, ExamResultUpdate
from app.services import exam_results_services
from app.services.exam_results_rules import ExamAttempt


def _post_data():
    return ExamResultCreate(
        MAHV="HV001",
        MAMH="MH001",
        LANTHI=1,
        NGTHI=date(2026, 6, 1),
        DIEM=Decimal("8.50")
    )


def _patch_valid_create(monkeypatch, attempts=(), completed=True):
    monkeypatch.setattr(exam_results_services, "student_exists_from_repo", lambda *args: True)
    monkeypatch.setattr(exam_results_services, "subject_exists_from_repo", lambda *args: True)
    monkeypatch.setattr(
        exam_results_services,
        "get_exam_attempts_from_repo",
        lambda *args: [
            {"LANTHI": row.attempt, "NGTHI": row.exam_date, "DIEM": row.score}
            for row in attempts
        ]
    )
    monkeypatch.setattr(
        exam_results_services,
        "subject_completed_before_exam_from_repo",
        lambda *args: completed
    )


def test_create_exam_result_recomputes_student_summary_in_same_transaction(monkeypatch):
    _patch_valid_create(monkeypatch)
    create = Mock(return_value=1)
    read = Mock(return_value={"MAHV": "HV001", "MAMH": "MH001", "LANTHI": 1})
    refresh = Mock(return_value=1)
    monkeypatch.setattr(exam_results_services, "create_exam_result_from_repo", create)
    monkeypatch.setattr(exam_results_services, "get_exam_result_from_repo", read)
    monkeypatch.setattr(exam_results_services, "refresh_student_exam_summary_from_repo", refresh)
    db = Mock()

    result = exam_results_services.create_exam_result(db, _post_data())

    assert result["LANTHI"] == 1
    create.assert_called_once_with(db, _post_data())
    read.assert_called_once_with(db, "HV001", "MH001", 1)
    refresh.assert_called_once_with(db, "HV001")
    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_create_exam_result_rejects_incomplete_subject_before_write(monkeypatch):
    _patch_valid_create(monkeypatch, completed=False)
    create = Mock()
    monkeypatch.setattr(exam_results_services, "create_exam_result_from_repo", create)
    db = Mock()

    with pytest.raises(InvalidInputError, match="complete the subject"):
        exam_results_services.create_exam_result(db, _post_data())

    create.assert_not_called()
    db.commit.assert_not_called()


def test_update_rejects_nonlatest_attempt_before_write(monkeypatch):
    attempts = (
        ExamAttempt(1, date(2026, 1, 1), Decimal("4.00")),
        ExamAttempt(2, date(2026, 2, 1), Decimal("6.00"))
    )
    _patch_valid_create(monkeypatch, attempts)
    update = Mock()
    monkeypatch.setattr(exam_results_services, "update_exam_result_from_repo", update)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="latest exam attempt"):
        exam_results_services.update_exam_result(
            db,
            "HV001",
            "MH001",
            1,
            ExamResultUpdate(NGTHI=date(2026, 1, 1), DIEM=Decimal("4.00"))
        )

    update.assert_not_called()
    db.commit.assert_not_called()


def test_update_latest_attempt_recomputes_summary_and_commits(monkeypatch):
    previous = ExamAttempt(1, date(2026, 1, 1), Decimal("4.00"))
    latest = ExamAttempt(2, date(2026, 2, 1), Decimal("6.00"))
    _patch_valid_create(monkeypatch, (previous, latest))
    update = Mock(return_value=1)
    read = Mock(return_value={"MAHV": "HV001", "MAMH": "MH001", "LANTHI": 2})
    refresh = Mock(return_value=1)
    monkeypatch.setattr(exam_results_services, "update_exam_result_from_repo", update)
    monkeypatch.setattr(exam_results_services, "get_exam_result_from_repo", read)
    monkeypatch.setattr(exam_results_services, "refresh_student_exam_summary_from_repo", refresh)
    db = Mock()
    request = ExamResultUpdate(
        NGTHI=date(2026, 2, 2),
        DIEM=Decimal("7.50")
    )

    exam_results_services.update_exam_result(
        db,
        "HV001",
        "MH001",
        2,
        request
    )

    update.assert_called_once_with(db, "HV001", "MH001", 2, request)
    refresh.assert_called_once_with(db, "HV001")
    db.commit.assert_called_once()


def test_delete_latest_attempt_recomputes_summary_and_commits(monkeypatch):
    _patch_valid_create(
        monkeypatch,
        (ExamAttempt(1, date(2026, 1, 1), Decimal("4.00")),)
    )
    delete = Mock(return_value=1)
    refresh = Mock(return_value=1)
    monkeypatch.setattr(exam_results_services, "delete_exam_result_from_repo", delete)
    monkeypatch.setattr(
        exam_results_services,
        "refresh_student_exam_summary_from_repo",
        refresh
    )
    db = Mock()

    exam_results_services.delete_exam_result(db, "HV001", "MH001", 1)

    delete.assert_called_once_with(db, "HV001", "MH001", 1)
    refresh.assert_called_once_with(db, "HV001")
    db.commit.assert_called_once()


def test_summary_write_failure_rolls_back_result_write(monkeypatch):
    _patch_valid_create(monkeypatch)
    monkeypatch.setattr(
        exam_results_services,
        "create_exam_result_from_repo",
        Mock(return_value=1)
    )
    monkeypatch.setattr(
        exam_results_services,
        "get_exam_result_from_repo",
        Mock(return_value={"MAHV": "HV001", "MAMH": "MH001", "LANTHI": 1})
    )
    monkeypatch.setattr(
        exam_results_services,
        "refresh_student_exam_summary_from_repo",
        Mock(side_effect=RuntimeError("summary write failed"))
    )
    db = Mock()

    with pytest.raises(RuntimeError, match="summary write failed"):
        exam_results_services.create_exam_result(db, _post_data())

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_repository_checks_strict_class_completion_and_binds_parameters():
    db = Mock()
    db.execute.return_value.scalar.return_value = 1

    completed = exam_results_queries.subject_completed_before_exam_from_repo(
        db,
        "HV001",
        "MH001",
        date(2026, 6, 1)
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert completed is True
    assert "gd.MALOP = hv.MALOP" in query
    assert "gd.DENNGAY < :exam_date" in query
    assert params == {
        "student_id": "HV001",
        "subject_id": "MH001",
        "exam_date": date(2026, 6, 1)
    }


def test_repository_insert_omits_computed_kqua_and_binds_values():
    db = Mock()
    db.execute.return_value.rowcount = 1
    data = _post_data()

    affected_rows = exam_results_queries.create_exam_result_from_repo(db, data)

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert affected_rows == 1
    assert "INSERT INTO KETQUATHI (MAHV, MAMH, LANTHI, NGTHI, DIEM)" in query
    assert "KQUA" not in query
    assert params == {
        "student_id": "HV001",
        "subject_id": "MH001",
        "attempt": 1,
        "exam_date": date(2026, 6, 1),
        "score": Decimal("8.50")
    }


def test_repository_summary_uses_latest_attempt_and_calculates_all_fields():
    db = Mock()
    db.execute.return_value.rowcount = 1

    exam_results_queries.refresh_student_exam_summary_from_repo(db, "HV001")

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert "ROW_NUMBER() OVER" in query
    assert "PARTITION BY MAMH" in query
    assert "ORDER BY LANTHI DESC" in query
    assert "DIEMTB = latest_scores.DIEMTB" in query
    assert "GHICHU = CASE" in query
    assert "N'Cấm thi'" in query
    assert params == {"student_id": "HV001"}
