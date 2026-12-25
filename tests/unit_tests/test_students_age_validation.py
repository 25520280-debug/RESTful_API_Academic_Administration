from datetime import date
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.exceptions import InvalidInputError
from app.routers import students_routers
from app.schemas.students_schemas import StudentCreate
from app.services import students_services


class FrozenDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 25)


@pytest.fixture
def student(monkeypatch):
    monkeypatch.setattr(students_services, "date", FrozenDate)

    def build_student(birth_date=date(2000, 1, 1)):
        return StudentCreate(
            MAHV="SV01",
            HO="Nguyen",
            TEN="An",
            NGSINH=birth_date,
            GIOITINH="Nam",
            MALOP="L01"
        )

    return build_student


def test_create_student_accepts_adult(student, monkeypatch):
    monkeypatch.setattr(students_services, "get_student_from_repo", Mock(return_value=None))
    monkeypatch.setattr(students_services, "get_class_from_repo", Mock(return_value={}))
    create = Mock()
    monkeypatch.setattr(students_services, "create_student_from_repo", create)
    monkeypatch.setattr(students_services, "sync_class_size_from_repo", Mock())
    db = Mock()

    students_services.create_student(db, student())

    create.assert_called_once_with(db, student())
    db.commit.assert_called_once()


def test_create_student_rejects_underage(student, monkeypatch):
    get_student = Mock()
    monkeypatch.setattr(students_services, "get_student_from_repo", get_student)

    with pytest.raises(InvalidInputError, match="at least 18"):
        students_services.create_student(db=Mock(), stud=student(date(2008, 12, 26)))

    get_student.assert_not_called()


def test_create_student_accepts_on_eighteenth_birthday(student, monkeypatch):
    monkeypatch.setattr(students_services, "get_student_from_repo", Mock(return_value=None))
    monkeypatch.setattr(students_services, "get_class_from_repo", Mock(return_value={}))
    monkeypatch.setattr(students_services, "create_student_from_repo", Mock())
    monkeypatch.setattr(students_services, "sync_class_size_from_repo", Mock())
    db = Mock()

    students_services.create_student(db, student(date(2008, 12, 25)))

    db.commit.assert_called_once()


def test_update_student_validates_age_and_updates_adult(student, monkeypatch):
    monkeypatch.setattr(
        students_services,
        "get_student_from_repo",
        Mock(return_value={
            "HO": "Old",
            "TEN": "Name",
            "NGSINH": date(2008, 12, 25),
            "GIOITINH": "Nam",
            "MALOP": "L01"
        })
    )
    monkeypatch.setattr(students_services, "get_class_from_repo", Mock(return_value={}))
    update = Mock(return_value=1)
    monkeypatch.setattr(students_services, "update_student_from_repo", update)
    monkeypatch.setattr(students_services, "sync_class_size_from_repo", Mock())
    db = Mock()
    updated_student = student(date(2008, 12, 25))

    students_services.update_student(db, updated_student)

    update.assert_called_once_with(db, updated_student)
    db.commit.assert_called_once()


def test_update_student_rejects_underage_before_repository_access(student, monkeypatch):
    get_student = Mock()
    monkeypatch.setattr(students_services, "get_student_from_repo", get_student)

    with pytest.raises(InvalidInputError, match="at least 18"):
        students_services.update_student(
            db=Mock(),
            stud=student(date(2008, 12, 26))
        )

    get_student.assert_not_called()


def test_student_schema_rejects_invalid_birth_date():
    with pytest.raises(ValidationError):
        StudentCreate(
            MAHV="SV01",
            HO="Nguyen",
            TEN="An",
            NGSINH="2008-02-30",
            GIOITINH="Nam",
            MALOP="L01"
        )


@pytest.mark.parametrize(
    ("route", "service_name"),
    [
        (students_routers.post_student, "create_student"),
        (students_routers.put_student, "update_student")
    ]
)
def test_student_write_routes_map_age_error_to_bad_request(
        route,
        service_name,
        monkeypatch
):
    monkeypatch.setattr(
        students_routers,
        service_name,
        Mock(side_effect=InvalidInputError("Student must be at least 18 years old !"))
    )

    with pytest.raises(HTTPException) as error:
        route(
            "SV01",
            "Nguyen",
            "An",
            date(2008, 12, 26),
            "Nam",
            "L01",
            db=Mock()
        )

    assert error.value.status_code == 400
