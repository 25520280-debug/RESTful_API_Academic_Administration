from unittest.mock import Mock

import pytest

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError
)
from app.repositories import prerequisites_repositories
from app.schemas.prerequisites_schemas import PrerequisiteCreate, PrerequisiteUpdate
from app.services import prerequisites_services


def _create_pair(subject_id="A", prerequisite_id="B"):
    return PrerequisiteCreate(
        MAMH=subject_id,
        MAMH_TRUOC=prerequisite_id
    )


def _update_pair(
        old_subject_id="A",
        old_prerequisite_id="B",
        subject_id="A",
        prerequisite_id="B"
):
    return PrerequisiteUpdate(
        OLD_MAMH=old_subject_id,
        OLD_MAMH_TRUOC=old_prerequisite_id,
        MAMH=subject_id,
        MAMH_TRUOC=prerequisite_id
    )


def _patch_valid_create(monkeypatch, conflicts, invalid_assignments=None):
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    monkeypatch.setattr(
        prerequisites_services,
        "prerequisite_exists",
        Mock(side_effect=conflicts)
    )
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        lambda *args: invalid_assignments or []
    )


def test_post_new_directed_pair_commits(monkeypatch):
    _patch_valid_create(monkeypatch, [False, False])
    create = Mock()
    monkeypatch.setattr(prerequisites_services, "create_prerequisite_from_repo", create)
    db = Mock()

    prerequisites_services.create_prerequisite(db, _create_pair())

    create.assert_called_once_with(db, _create_pair())
    db.commit.assert_called_once()


def test_post_exact_duplicate_is_conflict(monkeypatch):
    _patch_valid_create(monkeypatch, [True])
    create = Mock()
    monkeypatch.setattr(prerequisites_services, "create_prerequisite_from_repo", create)
    db = Mock()

    with pytest.raises(DuplicateResourceError):
        prerequisites_services.create_prerequisite(db, _create_pair())

    create.assert_not_called()
    db.commit.assert_not_called()


def test_post_reciprocal_pair_is_conflict(monkeypatch):
    _patch_valid_create(monkeypatch, [False, True])
    create = Mock()
    monkeypatch.setattr(prerequisites_services, "create_prerequisite_from_repo", create)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="Reciprocal"):
        prerequisites_services.create_prerequisite(db, _create_pair())

    create.assert_not_called()
    db.commit.assert_not_called()


def test_post_self_reference_is_invalid(monkeypatch):
    subject_exists = Mock(return_value=True)
    monkeypatch.setattr(prerequisites_services, "subject_exists", subject_exists)
    pair_exists = Mock()
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", pair_exists)
    db = Mock()

    with pytest.raises(InvalidInputError, match="own prerequisite"):
        prerequisites_services.create_prerequisite(db, _create_pair("A", "A"))

    subject_exists.assert_not_called()
    pair_exists.assert_not_called()
    db.commit.assert_not_called()


def test_put_unchanged_pair_excludes_current_row_and_commits(monkeypatch):
    pair_exists = Mock(side_effect=[True, False, False])
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", pair_exists)
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        lambda *args: []
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(prerequisites_services, "update_prerequisite_from_repo", update)
    db = Mock()

    prerequisites_services.update_prerequisite(db, _update_pair())

    assert pair_exists.call_args_list[1].args == (db, "A", "B", ("A", "B"))
    assert pair_exists.call_args_list[2].args == (db, "B", "A", ("A", "B"))
    update.assert_called_once()
    db.commit.assert_called_once()


def test_put_reversal_of_same_row_passes_rb18(monkeypatch):
    pair_exists = Mock(side_effect=[True, False, False])
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", pair_exists)
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    rb22_check = Mock(return_value=[])
    monkeypatch.setattr(
        prerequisites_services,
        "get_dependent_assignments_without_valid_prerequisite",
        rb22_check
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(prerequisites_services, "update_prerequisite_from_repo", update)
    db = Mock()

    prerequisites_services.update_prerequisite(
        db,
        _update_pair(subject_id="B", prerequisite_id="A")
    )

    assert pair_exists.call_args_list[1].args == (db, "B", "A", ("A", "B"))
    assert pair_exists.call_args_list[2].args == (db, "A", "B", ("A", "B"))
    rb22_check.assert_called_once_with(db, "B", "A")
    update.assert_called_once()
    db.commit.assert_called_once()


@pytest.mark.parametrize(
    ("conflicts", "exception_type"),
    [
        ([True], DuplicateResourceError),
        ([False, True], ResourceConflictError)
    ]
)
def test_put_rejects_exact_or_reciprocal_conflict_with_another_row(
        monkeypatch,
        conflicts,
        exception_type
):
    pair_exists = Mock(side_effect=[True, *conflicts])
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", pair_exists)
    monkeypatch.setattr(prerequisites_services, "subject_exists", lambda *args: True)
    update = Mock()
    monkeypatch.setattr(prerequisites_services, "update_prerequisite_from_repo", update)
    db = Mock()

    with pytest.raises(exception_type):
        prerequisites_services.update_prerequisite(
            db,
            _update_pair(subject_id="C", prerequisite_id="D")
        )

    update.assert_not_called()
    db.commit.assert_not_called()


def test_transitive_cycle_is_not_rejected(monkeypatch):
    _patch_valid_create(monkeypatch, [False] * 6)
    create = Mock()
    monkeypatch.setattr(prerequisites_services, "create_prerequisite_from_repo", create)
    db = Mock()

    for pair in (("A", "B"), ("B", "C"), ("C", "A")):
        prerequisites_services.create_prerequisite(db, _create_pair(*pair))

    assert create.call_count == 3
    assert db.commit.call_count == 3


def test_delete_does_not_run_reverse_pair_validation(monkeypatch):
    delete = Mock(return_value=1)
    monkeypatch.setattr(prerequisites_services, "delete_prerequisite_from_repo", delete)
    pair_exists = Mock()
    monkeypatch.setattr(prerequisites_services, "prerequisite_exists", pair_exists)
    db = Mock()

    prerequisites_services.delete_prerequisite(db, "A", "B")

    pair_exists.assert_not_called()
    delete.assert_called_once_with(db, "A", "B")
    db.commit.assert_called_once()


def test_pair_lookup_excludes_the_current_row_with_bound_parameters():
    db = Mock()
    db.execute.return_value.scalar.return_value = None

    exists = prerequisites_repositories.prerequisite_exists(
        db,
        "B",
        "A",
        exclude_pair=("A", "B")
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert exists is False
    assert "AND NOT" in query
    assert "MAMH = :exclude_subject_id" in query
    assert params == {
        "subject_id": "B",
        "prerequisite_id": "A",
        "exclude_subject_id": "A",
        "exclude_prerequisite_id": "B"
    }


def test_relation_write_error_rolls_back(monkeypatch):
    _patch_valid_create(monkeypatch, [False, False])
    monkeypatch.setattr(
        prerequisites_services,
        "create_prerequisite_from_repo",
        Mock(side_effect=RuntimeError("write failed"))
    )
    db = Mock()

    with pytest.raises(RuntimeError, match="write failed"):
        prerequisites_services.create_prerequisite(db, _create_pair())

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
