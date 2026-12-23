from unittest.mock import Mock

import pytest

from app.core.exceptions import ResourceConflictError
from app.repositories import subjects_repositories
from app.schemas.subjects_schemas import SubjectCreate
from app.services import subjects_services


@pytest.fixture
def subject():
    return SubjectCreate(
        MAMH="SUB01",
        TENMH="Subject",
        TCLT=3,
        TCTH=1,
        MAKHOA="K02"
    )


def _patch_update_dependencies(monkeypatch, current_department="K01"):
    monkeypatch.setattr(
        subjects_services,
        "get_subject_from_repo",
        Mock(return_value={"MAMH": "SUB01", "MAKHOA": current_department})
    )
    monkeypatch.setattr(subjects_services, "_validate_subject", Mock())
    incompatible = Mock(return_value=False)
    monkeypatch.setattr(
        subjects_services,
        "subject_has_incompatible_assignments",
        incompatible
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(subjects_services, "update_subject_from_repo", update)
    return incompatible, update


def test_put_subject_department_change_without_assignments_commits(subject, monkeypatch):
    incompatible, update = _patch_update_dependencies(monkeypatch)
    db = Mock()

    subjects_services.update_subject(db, subject)

    incompatible.assert_called_once_with(db, "SUB01", "K02")
    update.assert_called_once_with(db, subject)
    db.commit.assert_called_once()


def test_put_subject_department_change_with_compatible_assignments_commits(
        subject,
        monkeypatch
):
    monkeypatch.setattr(
        subjects_services,
        "get_subject_from_repo",
        Mock(return_value={"MAMH": "SUB01", "MAKHOA": "K01"})
    )
    monkeypatch.setattr(subjects_services, "_validate_subject", Mock())
    update = Mock(return_value=1)
    monkeypatch.setattr(subjects_services, "update_subject_from_repo", update)
    db = Mock()
    db.execute.return_value.scalar.return_value = None

    subjects_services.update_subject(db, subject)

    statement, params = db.execute.call_args.args
    assert "gv.MAKHOA IS NULL OR gv.MAKHOA <> :department_id" in str(statement)
    assert params == {"subject_id": "SUB01", "department_id": "K02"}
    update.assert_called_once_with(db, subject)
    db.commit.assert_called_once()


def test_put_subject_department_change_with_incompatible_assignment_is_conflict(
        subject,
        monkeypatch
):
    incompatible, update = _patch_update_dependencies(monkeypatch)
    incompatible.return_value = True
    db = Mock()

    with pytest.raises(ResourceConflictError, match="department conflicts"):
        subjects_services.update_subject(db, subject)

    update.assert_not_called()
    db.commit.assert_not_called()


def test_put_subject_with_unchanged_department_skips_assignment_check(
        subject,
        monkeypatch
):
    incompatible, update = _patch_update_dependencies(
        monkeypatch,
        current_department="K02"
    )
    db = Mock()

    subjects_services.update_subject(db, subject)

    incompatible.assert_not_called()
    update.assert_called_once_with(db, subject)
    db.commit.assert_called_once()


def test_incompatible_assignment_query_binds_scope_and_detects_null_teacher_department():
    db = Mock()
    db.execute.return_value.scalar.return_value = 1

    incompatible = subjects_repositories.subject_has_incompatible_assignments(
        db,
        "SUB01",
        "K02"
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert incompatible is True
    assert "gd.MAMH = :subject_id" in query
    assert "gd.MAGV IS NOT NULL" in query
    assert "gv.MAKHOA IS NULL OR gv.MAKHOA <> :department_id" in query
    assert params == {"subject_id": "SUB01", "department_id": "K02"}
    assert "SUB01" not in query
    assert "K02" not in query


def test_null_proposed_department_treats_every_assigned_teacher_as_incompatible():
    db = Mock()
    db.execute.return_value.scalar.return_value = 1

    incompatible = subjects_repositories.subject_has_incompatible_assignments(
        db,
        "SUB01",
        None
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert incompatible is True
    assert "gd.MAMH = :subject_id" in query
    assert "gd.MAGV IS NOT NULL" in query
    assert params == {"subject_id": "SUB01"}
    assert "<>" not in query


def test_subject_update_write_error_rolls_back(subject, monkeypatch):
    incompatible, update = _patch_update_dependencies(monkeypatch)
    update.side_effect = RuntimeError("write failed")
    db = Mock()

    with pytest.raises(RuntimeError, match="write failed"):
        subjects_services.update_subject(db, subject)

    incompatible.assert_called_once_with(db, "SUB01", "K02")
    db.rollback.assert_called_once()
    db.commit.assert_not_called()
