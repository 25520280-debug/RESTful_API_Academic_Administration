from unittest.mock import Mock

from app.repositories import subjects_repositories
from app.schemas.subjects_schemas import SubjectCreate
from app.services import subjects_services


def _subject():
    return SubjectCreate(
        MAMH="SUB01",
        TENMH="Subject",
        TCLT=8,
        TCTH=1,
        MAKHOA="K02"
    )


def test_subject_update_commits_when_valid(monkeypatch):
    subject = _subject()
    monkeypatch.setattr(
        subjects_services,
        "get_subject_from_repo",
        Mock(return_value={"MAMH": "SUB01", "MAKHOA": "K01"})
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(subjects_services, "update_subject_from_repo", update)
    db = Mock()

    subjects_services.update_subject(db, subject)

    update.assert_called_once_with(db, subject)
    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_subject_dependency_query_only_checks_exam_results():
    db = Mock()
    db.execute.return_value.scalar.return_value = 1

    has_dependencies = subjects_repositories.subject_has_dependencies(db, "SUB01")

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert has_dependencies is True
    assert "KETQUATHI" in query
    assert "DIEUKIEN" not in query
    assert "GIANGDAY" not in query
    assert params == {"id": "SUB01"}


def test_subject_write_error_rolls_back(monkeypatch):
    subject = _subject()
    monkeypatch.setattr(
        subjects_services,
        "get_subject_from_repo",
        Mock(return_value={"MAMH": "SUB01", "MAKHOA": "K02"})
    )
    monkeypatch.setattr(
        subjects_services,
        "update_subject_from_repo",
        Mock(side_effect=RuntimeError("write failed"))
    )
    db = Mock()

    try:
        subjects_services.update_subject(db, subject)
    except RuntimeError as error:
        assert str(error) == "write failed"
    else:
        raise AssertionError("Expected the repository error to be raised")

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
