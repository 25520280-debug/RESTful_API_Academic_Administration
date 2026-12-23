from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.core.exceptions import InvalidInputError, ResourceConflictError
from app.repositories import (
    prerequisites_repositories,
    teaching_assignments_repositories
)
from app.schemas.prerequisites_schemas import PrerequisiteCreate, PrerequisiteUpdate
from app.schemas.teaching_assignments_schemas import TeachingAssignmentCreate
from app.services import prerequisites_services, teaching_assignments_services


@pytest.fixture
def assignment():
    return TeachingAssignmentCreate(
        MALOP="L01",
        MAMH="D",
        MAGV=None,
        HOCKY=1,
        NAM=2026,
        TUNGAY=date(2026, 3, 1),
        DENNGAY=date(2026, 4, 1)
    )


def _patch_valid_assignment_dependencies(monkeypatch, unmet_prerequisites=None):
    monkeypatch.setattr(teaching_assignments_services, "class_exists", lambda *args: True)
    monkeypatch.setattr(teaching_assignments_services, "subject_exists", lambda *args: True)
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_prerequisite_subjects_without_valid_schedule",
        lambda *args: unmet_prerequisites or []
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "count_class_semester_subjects",
        lambda *args: 0
    )


def test_validate_assignment_accepts_no_prerequisites(assignment, monkeypatch):
    _patch_valid_assignment_dependencies(monkeypatch)

    teaching_assignments_services._validate_assignment(Mock(), assignment)


def test_validate_assignment_accepts_one_earlier_prerequisite_schedule(
        assignment,
        monkeypatch
):
    _patch_valid_assignment_dependencies(monkeypatch, [])

    teaching_assignments_services._validate_assignment(Mock(), assignment)


def test_validate_assignment_accepts_multiple_valid_prerequisites(assignment, monkeypatch):
    _patch_valid_assignment_dependencies(monkeypatch, [])
    get_unmet = Mock(return_value=[])
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_prerequisite_subjects_without_valid_schedule",
        get_unmet
    )
    db = Mock()

    teaching_assignments_services._validate_assignment(db, assignment)

    get_unmet.assert_called_once_with(db, "L01", "D", date(2026, 3, 1))


def test_validate_assignment_rejects_one_unmet_prerequisite(assignment, monkeypatch):
    _patch_valid_assignment_dependencies(monkeypatch, ["P2"])

    with pytest.raises(InvalidInputError, match="Every prerequisite subject"):
        teaching_assignments_services._validate_assignment(Mock(), assignment)


def test_prerequisite_schedule_query_uses_same_class_and_strict_boundary():
    db = Mock()
    db.execute.return_value.fetchall.return_value = [
        SimpleNamespace(_mapping={"MAMH_TRUOC": "P"})
    ]

    missing = teaching_assignments_repositories.get_prerequisite_subjects_without_valid_schedule(
        db,
        "L01",
        "D",
        date(2026, 3, 1)
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert missing == ["P"]
    assert "NOT EXISTS" in query
    assert "p.MALOP = :class_id" in query
    assert "p.DENNGAY < :start_date" in query
    assert "LEFT JOIN" not in query
    assert params == {
        "class_id": "L01",
        "subject_id": "D",
        "start_date": date(2026, 3, 1)
    }


def test_schedule_change_query_combines_proposed_and_existing_schedules():
    db = Mock()
    db.execute.return_value.fetchall.return_value = []

    teaching_assignments_repositories.get_dependents_without_valid_prerequisite_after_schedule_change(
        db,
        "L01",
        "P",
        proposed_end_date=date(2026, 3, 10),
        exclude_current_assignment=True
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert "OR :proposed_end_date < d.TUNGAY" in query
    assert "p.DENNGAY < d.TUNGAY" in query
    assert "p.MALOP = :class_id" in query
    assert "p.MAMH = :prerequisite_subject_id" in query
    assert params == {
        "class_id": "L01",
        "prerequisite_subject_id": "P",
        "proposed_end_date": date(2026, 3, 10)
    }


def test_post_assignment_checks_dependent_order_before_insert(assignment, monkeypatch):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: None
    )
    validate_assignment = Mock()
    monkeypatch.setattr(
        teaching_assignments_services,
        "_validate_assignment",
        validate_assignment
    )
    validate_change = Mock()
    monkeypatch.setattr(
        teaching_assignments_services,
        "_validate_prerequisite_schedule_change",
        validate_change
    )
    create = Mock()
    monkeypatch.setattr(teaching_assignments_services, "create_assignment_from_repo", create)
    db = Mock()

    teaching_assignments_services.create_assignment(db, assignment)

    validate_assignment.assert_called_once_with(db, assignment)
    validate_change.assert_called_once_with(
        db,
        "L01",
        "D",
        proposed_end_date=date(2026, 4, 1)
    )
    create.assert_called_once_with(db, assignment)
    db.commit.assert_called_once()


def test_put_assignment_checks_proposed_dates_and_excludes_replaced_schedule(
        assignment,
        monkeypatch
):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: {"MALOP": "L01", "MAMH": "D"}
    )
    validate_assignment = Mock()
    monkeypatch.setattr(
        teaching_assignments_services,
        "_validate_assignment",
        validate_assignment
    )
    validate_change = Mock()
    monkeypatch.setattr(
        teaching_assignments_services,
        "_validate_prerequisite_schedule_change",
        validate_change
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "update_assignment_from_repo",
        lambda *args: 1
    )
    db = Mock()

    teaching_assignments_services.update_assignment(db, assignment)

    validate_assignment.assert_called_once_with(
        db,
        assignment,
        exclude_subject_id="D"
    )
    validate_change.assert_called_once_with(
        db,
        "L01",
        "D",
        proposed_end_date=date(2026, 4, 1),
        exclude_current_assignment=True
    )
    db.commit.assert_called_once()


def test_put_assignment_is_blocked_when_last_valid_prerequisite_schedule_is_lost(
        assignment,
        monkeypatch
):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: {"MALOP": "L01", "MAMH": "P"}
    )
    monkeypatch.setattr(teaching_assignments_services, "_validate_assignment", Mock())
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_dependents_without_valid_prerequisite_after_schedule_change",
        lambda *args: [{"MALOP": "L01", "MAMH": "D"}]
    )
    update = Mock()
    monkeypatch.setattr(teaching_assignments_services, "update_assignment_from_repo", update)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="invalidate a dependent"):
        teaching_assignments_services.update_assignment(db, assignment)

    update.assert_not_called()
    db.commit.assert_not_called()


def test_delete_prerequisite_schedule_is_blocked_if_dependents_become_invalid(
        monkeypatch
):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: {"MALOP": "L01", "MAMH": "P"}
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "assignment_has_exam_results",
        lambda *args: False
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_dependents_without_valid_prerequisite_after_schedule_change",
        lambda *args: [{"MALOP": "L01", "MAMH": "D"}]
    )
    delete = Mock()
    monkeypatch.setattr(teaching_assignments_services, "delete_assignment_from_repo", delete)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="invalidate a dependent"):
        teaching_assignments_services.delete_assignment(db, "L01", "P")

    delete.assert_not_called()
    db.commit.assert_not_called()


def test_delete_dependent_assignment_does_not_run_dependent_order_check(monkeypatch):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: {"MALOP": "L01", "MAMH": "D"}
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "assignment_has_exam_results",
        lambda *args: False
    )
    schedule_change_check = Mock(return_value=[])
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_dependents_without_valid_prerequisite_after_schedule_change",
        schedule_change_check
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "delete_assignment_from_repo",
        lambda *args: 1
    )
    dependent_check = Mock()
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_prerequisite_subjects_without_valid_schedule",
        dependent_check
    )
    db = Mock()

    teaching_assignments_services.delete_assignment(db, "L01", "D")

    dependent_check.assert_not_called()
    schedule_change_check.assert_called_once()
    db.commit.assert_called_once()


def test_late_schedule_is_allowed_when_an_earlier_schedule_remains(monkeypatch):
    schedule_change_check = Mock(return_value=[])
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_dependents_without_valid_prerequisite_after_schedule_change",
        schedule_change_check
    )

    teaching_assignments_services._validate_prerequisite_schedule_change(
        Mock(),
        "L01",
        "P",
        proposed_end_date=date(2026, 6, 1)
    )

    schedule_change_check.assert_called_once()


def test_schedule_delete_is_allowed_when_an_earlier_schedule_remains(monkeypatch):
    schedule_change_check = Mock(return_value=[])
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_dependents_without_valid_prerequisite_after_schedule_change",
        schedule_change_check
    )

    teaching_assignments_services._validate_prerequisite_schedule_change(
        Mock(),
        "L01",
        "P",
        exclude_current_assignment=True
    )

    schedule_change_check.assert_called_once()


def test_create_prerequisite_rejects_existing_dependents_without_valid_schedule(
        monkeypatch
):
    prerequisite = PrerequisiteCreate(MAMH="D", MAMH_TRUOC="P")
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", lambda *args: False)
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        lambda *args: [{"MALOP": "L01", "MAMH": "D"}]
    )
    create = Mock()
    monkeypatch.setattr(prerequisites_services, "create_prerequisite_from_repo", create)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="conflicts with existing teaching"):
        prerequisites_services.create_prerequisite(db, prerequisite)

    create.assert_not_called()
    db.commit.assert_not_called()


def test_update_prerequisite_checks_proposed_direction_for_all_assignments(monkeypatch):
    prerequisite = PrerequisiteUpdate(
        OLD_MAMH="D",
        OLD_MAMH_TRUOC="P",
        MAMH="E",
        MAMH_TRUOC="Q"
    )
    exists = Mock(side_effect=[True, False, False])
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", exists)
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    invalid_assignments = Mock(return_value=[{"MALOP": "L02", "MAMH": "E"}])
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        invalid_assignments
    )
    update = Mock()
    monkeypatch.setattr(prerequisites_services, "update_prerequisite_from_repo", update)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="conflicts with existing teaching"):
        prerequisites_services.update_prerequisite(db, prerequisite)

    invalid_assignments.assert_called_once_with(db, "E", "Q")
    update.assert_not_called()
    db.commit.assert_not_called()


def test_delete_prerequisite_does_not_run_rb22_validation(monkeypatch):
    delete = Mock(return_value=1)
    monkeypatch.setattr(prerequisites_services, "delete_prerequisite_from_repo", delete)
    rb22_check = Mock()
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        rb22_check
    )
    db = Mock()

    prerequisites_services.delete_prerequisite(db, "D", "P")

    rb22_check.assert_not_called()
    delete.assert_called_once_with(db, "D", "P")
    db.commit.assert_called_once()


def test_assignment_write_error_rolls_back(assignment, monkeypatch):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: None
    )
    monkeypatch.setattr(teaching_assignments_services, "_validate_assignment", Mock())
    monkeypatch.setattr(
        teaching_assignments_services,
        "_validate_prerequisite_schedule_change",
        Mock()
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "create_assignment_from_repo",
        Mock(side_effect=RuntimeError("write failed"))
    )
    db = Mock()

    with pytest.raises(RuntimeError, match="write failed"):
        teaching_assignments_services.create_assignment(db, assignment)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_failed_dependent_validation_performs_no_assignment_write(
        assignment,
        monkeypatch
):
    monkeypatch.setattr(
        teaching_assignments_services,
        "get_assignment_from_repo",
        lambda *args: None
    )
    monkeypatch.setattr(
        teaching_assignments_services,
        "_validate_assignment",
        Mock(side_effect=InvalidInputError("missing prerequisite schedule"))
    )
    create = Mock()
    monkeypatch.setattr(teaching_assignments_services, "create_assignment_from_repo", create)
    db = Mock()

    with pytest.raises(InvalidInputError, match="missing prerequisite"):
        teaching_assignments_services.create_assignment(db, assignment)

    create.assert_not_called()
    db.commit.assert_not_called()


def test_prerequisite_write_error_rolls_back(monkeypatch):
    prerequisite = PrerequisiteCreate(MAMH="D", MAMH_TRUOC="P")
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", lambda *args: False)
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        lambda *args: []
    )
    monkeypatch.setattr(
        prerequisites_services,
        "create_prerequisite_from_repo",
        Mock(side_effect=RuntimeError("write failed"))
    )
    db = Mock()

    with pytest.raises(RuntimeError, match="write failed"):
        prerequisites_services.create_prerequisite(db, prerequisite)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_prerequisite_relation_query_uses_class_scoped_strict_exists():
    db = Mock()
    db.execute.return_value.fetchall.return_value = [
        SimpleNamespace(_mapping={"MALOP": "L01", "MAMH": "D"})
    ]

    invalid = prerequisites_repositories.get_dependent_assignments_without_valid_prerequisite(
        db,
        "D",
        "P"
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert invalid == [{"MALOP": "L01", "MAMH": "D"}]
    assert "NOT EXISTS" in query
    assert "p.MALOP = d.MALOP" in query
    assert "p.DENNGAY < d.TUNGAY" in query
    assert params == {"subject_id": "D", "prerequisite_id": "P"}
