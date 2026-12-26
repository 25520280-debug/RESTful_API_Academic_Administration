from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.core.exceptions import (
    DuplicateResourceError,
    ResourceNotFoundError
)
from app.repositories import exam_results_queries
from app.schemas.exam_results_schemas import ExamResultCreate, ExamResultUpdate
from app.services import exam_results_services


def _create_data():
    return ExamResultCreate(
        MAHV="HV001",
        MAMH="MH001",
        NGTHI=date(2026, 6, 1),
        DIEM=Decimal("8.50")
    )


def _patch_existing_references(monkeypatch):
    monkeypatch.setattr(exam_results_services, "student_exists_from_repo", lambda *args: True)
    monkeypatch.setattr(exam_results_services, "subject_exists_from_repo", lambda *args: True)


def test_create_result_recomputes_summary_and_commits(monkeypatch):
    _patch_existing_references(monkeypatch)
    monkeypatch.setattr(exam_results_services, "get_exam_result_from_repo", Mock(
        side_effect=[
            None,
            {"MAHV": "HV001", "MAMH": "MH001", "DIEM": Decimal("8.50")}
        ]
    ))
    create = Mock(return_value=1)
    refresh = Mock(return_value=1)
    monkeypatch.setattr(exam_results_services, "create_exam_result_from_repo", create)
    monkeypatch.setattr(
        exam_results_services, "refresh_student_exam_summary_from_repo", refresh
    )
    db = Mock()

    result = exam_results_services.create_exam_result(db, _create_data())

    assert result["DIEM"] == Decimal("8.50")
    create.assert_called_once_with(db, _create_data())
    refresh.assert_called_once_with(db, "HV001")
    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_create_duplicate_student_subject_pair_is_rejected(monkeypatch):
    _patch_existing_references(monkeypatch)
    monkeypatch.setattr(
        exam_results_services,
        "get_exam_result_from_repo",
        Mock(return_value={"MAHV": "HV001", "MAMH": "MH001"})
    )
    create = Mock()
    monkeypatch.setattr(exam_results_services, "create_exam_result_from_repo", create)

    with pytest.raises(DuplicateResourceError):
        exam_results_services.create_exam_result(Mock(), _create_data())

    create.assert_not_called()


def test_update_result_recomputes_summary(monkeypatch):
    _patch_existing_references(monkeypatch)
    monkeypatch.setattr(
        exam_results_services,
        "get_exam_result_from_repo",
        Mock(side_effect=[
            {"MAHV": "HV001", "MAMH": "MH001"},
            {"MAHV": "HV001", "MAMH": "MH001", "DIEM": Decimal("9.00")}
        ])
    )
    update = Mock(return_value=1)
    refresh = Mock(return_value=1)
    monkeypatch.setattr(exam_results_services, "update_exam_result_from_repo", update)
    monkeypatch.setattr(
        exam_results_services, "refresh_student_exam_summary_from_repo", refresh
    )
    db = Mock()
    request = ExamResultUpdate(
        NGTHI=date(2026, 6, 2),
        DIEM=Decimal("9.00")
    )

    exam_results_services.update_exam_result(db, "HV001", "MH001", request)

    update.assert_called_once_with(db, "HV001", "MH001", request)
    refresh.assert_called_once_with(db, "HV001")
    db.commit.assert_called_once()


def test_delete_result_recomputes_summary(monkeypatch):
    _patch_existing_references(monkeypatch)
    delete = Mock(return_value=1)
    refresh = Mock(return_value=1)
    monkeypatch.setattr(exam_results_services, "delete_exam_result_from_repo", delete)
    monkeypatch.setattr(
        exam_results_services, "refresh_student_exam_summary_from_repo", refresh
    )
    db = Mock()

    exam_results_services.delete_exam_result(db, "HV001", "MH001")

    delete.assert_called_once_with(db, "HV001", "MH001")
    refresh.assert_called_once_with(db, "HV001")
    db.commit.assert_called_once()


def test_missing_reference_is_rejected_before_write(monkeypatch):
    monkeypatch.setattr(exam_results_services, "student_exists_from_repo", lambda *args: False)
    monkeypatch.setattr(exam_results_services, "subject_exists_from_repo", lambda *args: True)
    create = Mock()
    monkeypatch.setattr(exam_results_services, "create_exam_result_from_repo", create)

    with pytest.raises(ResourceNotFoundError, match="Student not found"):
        exam_results_services.create_exam_result(Mock(), _create_data())

    create.assert_not_called()


def test_repository_insert_omits_attempt_and_computed_columns():
    db = Mock()
    db.execute.return_value.rowcount = 1
    data = _create_data()

    affected_rows = exam_results_queries.create_exam_result_from_repo(db, data)

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert affected_rows == 1
    assert "INSERT INTO KETQUATHI (MAHV, MAMH, NGTHI, DIEM)" in query
    assert "LANTHI" not in query
    assert "KQUA" not in query
    assert params == {
        "student_id": "HV001",
        "subject_id": "MH001",
        "exam_date": date(2026, 6, 1),
        "score": Decimal("8.50")
    }


def test_summary_uses_average_rounding_and_clears_legacy_note():
    db = Mock()
    db.execute.return_value.rowcount = 1

    exam_results_queries.refresh_student_exam_summary_from_repo(db, "HV001")

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert "AVG(CAST(DIEM AS decimal(10, 2)))" in query
    assert "ROUND(" in query
    assert "DIEMTB >= 9" in query
    assert "DIEMTB >= 8" in query
    assert "DIEMTB >= 6.5" in query
    assert "DIEMTB >= 5" in query
    assert "'XS'" in query
    assert "'G'" in query
    assert "'K'" in query
    assert "'TB'" in query
    assert "'Y'" in query
    assert "GHICHU = NULL" in query
    assert "LANTHI" not in query
    assert params == {"student_id": "HV001"}


def test_write_failure_rolls_back(monkeypatch):
    _patch_existing_references(monkeypatch)
    monkeypatch.setattr(
        exam_results_services,
        "get_exam_result_from_repo",
        Mock(side_effect=[None, {"MAHV": "HV001", "MAMH": "MH001"}])
    )
    monkeypatch.setattr(
        exam_results_services,
        "create_exam_result_from_repo",
        Mock(return_value=1)
    )
    monkeypatch.setattr(
        exam_results_services,
        "refresh_student_exam_summary_from_repo",
        Mock(side_effect=RuntimeError("summary write failed"))
    )
    db = Mock()

    with pytest.raises(RuntimeError, match="summary write failed"):
        exam_results_services.create_exam_result(db, _create_data())

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
