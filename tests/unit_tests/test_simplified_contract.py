import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock, call
from urllib.parse import parse_qsl, urlsplit

import pytest
from fastapi import FastAPI
from pydantic import ValidationError

from app.core.exceptions import InvalidInputError
from app.repositories.classes_repositories import (
    create_class_from_repo,
    get_class_from_repo
)
from app.repositories.departments_repositories import department_head_is_valid
from app.routers import (
    accounts_routers,
    auth_routers,
    classes_routers,
    departments_routers,
    exam_results_routers,
    students_routers,
    subjects_routers,
    teachers_routers
)
from app.schemas.classes_schemas import ClassCreate
from app.schemas.exam_results_schemas import ExamResultCreate
from app.schemas.students_schemas import StudentCreate
from app.schemas.teachers_schemas import TeacherCreate
from app.services import classes_services, students_services, teachers_services


def _simplified_openapi():
    app = FastAPI()
    for router, prefix in (
        (accounts_routers, "/accounts"),
        (auth_routers, "/auth"),
        (classes_routers, "/classes"),
        (departments_routers, "/departments"),
        (exam_results_routers, "/exam-results"),
        (students_routers, "/students"),
        (subjects_routers, "/subjects"),
        (teachers_routers, "/teachers")
    ):
        app.include_router(router.router, prefix=prefix)
    return app.openapi()


def test_openapi_exposes_only_the_simplified_business_groups():
    paths = _simplified_openapi()["paths"]

    assert not any(
        path.startswith(("/prerequisites", "/teaching-assignments", "/statistics"))
        for path in paths
    )
    assert "/accounts/{username}" in paths
    assert "/exam-results/{student_id}/{subject_id}" in paths
    assert not any(path.count("{") > 2 for path in paths if path.startswith("/exam-results"))


def test_postman_collection_matches_openapi_contract_without_secrets():
    spec = _simplified_openapi()
    collection_path = (
        Path(__file__).resolve().parents[1]
        / "api_tests"
        / "AcademicAdministration.postman_collection.json"
    )
    collection = json.loads(collection_path.read_text(encoding="utf-8"))
    variables = {
        variable["key"]: variable["value"]
        for variable in collection["variable"]
    }
    operations = {
        (method.upper(), path): operation
        for path, path_operations in spec["paths"].items()
        for method, operation in path_operations.items()
        if method in {"get", "post", "put", "patch", "delete"}
    }

    assert collection["auth"]["type"] == "bearer"
    assert collection["auth"]["bearer"] == [
        {"key": "token", "value": "{{token}}", "type": "string"}
    ]
    assert variables["api_base"] == "http://127.0.0.1:8000"
    assert variables["token"] == ""
    assert len(collection["item"]) == len(operations)
    assert all(
        item.get("event")
        and any(
            event.get("listen") == "test"
            and any(
                "pm.response.to.have.status(" in line
                for line in event.get("script", {}).get("exec", [])
            )
            for event in item["event"]
        )
        for item in collection["item"]
    )
    assert not any(
        path.startswith(("/prerequisites", "/teaching-assignments", "/statistics"))
        for _, path in operations
    )

    collection_operations = set()
    for item in collection["item"]:
        request = item["request"]
        parsed_url = urlsplit(
            request["url"].replace("{{api_base}}", "http://localhost", 1)
        )
        path = re.sub(r"\{\{([^{}]+)\}\}", r"{\1}", parsed_url.path)
        method = request["method"].upper()
        collection_operations.add((method, path))
        operation = operations[(method, path)]

        query_parameters = {
            parameter["name"]: parameter
            for parameter in operation.get("parameters", [])
            if parameter["in"] == "query"
        }
        query_names = {
            key for key, _ in parse_qsl(parsed_url.query, keep_blank_values=True)
        }
        assert query_names <= set(query_parameters)
        assert {
            name for name, parameter in query_parameters.items()
            if parameter.get("required")
        } <= query_names

        if operation.get("security"):
            assert "auth" not in request
        else:
            assert request.get("auth", {}).get("type") == "noauth"

        content = operation.get("requestBody", {}).get("content", {})
        if not content:
            assert "body" not in request
        else:
            content_type = next(iter(content))
            body_schema = content[content_type]["schema"]
            if "$ref" in body_schema:
                schema_name = body_schema["$ref"].rsplit("/", 1)[-1]
                body_schema = spec["components"]["schemas"][schema_name]
            expected_fields = set(body_schema.get("properties", {}))
            body = request["body"]
            if content_type == "application/x-www-form-urlencoded":
                assert body["mode"] == "urlencoded"
                fields = {
                    field["key"]: field["value"]
                    for field in body["urlencoded"]
                }
            else:
                assert content_type == "application/json"
                assert body["mode"] == "raw"
                fields = json.loads(body["raw"])
            assert set(fields) == expected_fields
            assert all(value == "{{" + key + "}}" for key, value in fields.items())

        success_schemas = []
        for status, response in operation.get("responses", {}).items():
            if not status.isdigit() or not 200 <= int(status) < 300:
                continue
            response_schema = response.get("content", {}).get(
                "application/json", {}
            ).get("schema")
            assert response_schema
            success_schemas.append(
                f"{status}: {response_schema.get('$ref', 'JSON response schema')}"
            )
        assert item["description"] == (
            "Documented success response schemas: " + "; ".join(success_schemas)
        )

    assert collection_operations == set(operations)
    login_item = next(
        item for item in collection["item"]
        if item["name"] == "POST /auth/login"
    )
    login_test_script = "\n".join(
        line
        for event in login_item.get("event", [])
        for line in event.get("script", {}).get("exec", [])
    )
    assert "pm.collectionVariables.set('token'" in login_test_script
    used_variables = {
        name
        for item in collection["item"]
        for name in re.findall(
            r"\{\{([^{}]+)\}\}",
            json.dumps(item["request"])
        )
    }
    assert used_variables <= set(variables)
    assert variables["MATKHAU"] == ""
    assert variables["TENDANGNHAP"] == ""


@pytest.mark.parametrize(
    ("schema", "values"),
    [
        (
            ClassCreate,
            {"MALOP": "K11", "TENLOP": "Class", "SISO": 30}
        ),
        (
            StudentCreate,
            {
                "MAHV": "K1101",
                "HO": "Nguyen",
                "TEN": "An",
                "NGSINH": date(2000, 1, 1),
                "GIOITINH": "Nam",
                "MALOP": "K11",
                "DIEMTB": 9.0
            }
        ),
        (
            ExamResultCreate,
            {
                "MAHV": "K1101",
                "MAMH": "CSDL",
                "NGTHI": date(2026, 1, 1),
                "DIEM": Decimal("8.5"),
                "LANTHI": 1
            }
        )
    ]
)
def test_clients_cannot_supply_automatically_managed_fields(schema, values):
    with pytest.raises(ValidationError):
        schema(**values)


def test_teacher_salary_is_a_nonnegative_whole_vnd_amount():
    values = {
        "MAGV": "GV01",
        "HOTEN": "Teacher",
        "MUCLUONG": Decimal("15000000")
    }
    assert TeacherCreate(**values).MUCLUONG == Decimal("15000000")
    with pytest.raises(ValidationError):
        TeacherCreate(**{**values, "MUCLUONG": Decimal("15000000.50")})


def test_class_reads_compute_enrollment_count_instead_of_stored_siso():
    db = Mock()
    db.execute.return_value.fetchone.return_value._mapping = {
        "MALOP": "K11",
        "TENLOP": "Class",
        "TRGLOP": None,
        "SISO": 3,
        "MAGVCN": None
    }

    result = get_class_from_repo(db, "K11")

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert result["SISO"] == 3
    assert "SELECT COUNT(*) FROM HOCVIEN" in query
    assert "LOP l" in query
    assert "SISO =" not in query
    assert params == {"class_id": "K11"}


def test_new_class_insert_does_not_write_automatic_size():
    db = Mock()
    create_class_from_repo(
        db,
        ClassCreate(MALOP="K11", TENLOP="Class")
    )

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert "INSERT INTO LOP (MALOP, TENLOP, TRGLOP, MAGVCN)" in query
    assert "SISO" not in query
    assert params == {
        "class_id": "K11",
        "name": "Class",
        "homeroom_teacher_id": None
    }


def test_department_head_query_requires_existing_teacher_in_same_department():
    db = Mock()
    db.execute.return_value.scalar.return_value = 1

    assert department_head_is_valid(db, "GV01", "KHMT")

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert "MAGV = :teacher_id" in query
    assert "MAKHOA = :department_id" in query
    assert "HOCVI" not in query
    assert params == {"teacher_id": "GV01", "department_id": "KHMT"}


def test_class_leader_must_belong_to_the_class(monkeypatch):
    monkeypatch.setattr(
        classes_services,
        "get_class_from_repo",
        Mock(return_value={"MALOP": "K11"})
    )
    monkeypatch.setattr(classes_services, "teacher_exists", Mock(return_value=True))
    monkeypatch.setattr(
        classes_services,
        "student_belongs_to_class",
        Mock(return_value=True)
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(classes_services, "update_class_from_repo", update)

    classes_services.update_class(
        Mock(),
        ClassCreate(MALOP="K11", TENLOP="Class", TRGLOP="K1101")
    )

    update.assert_called_once()


def test_class_rejects_a_leader_from_another_class(monkeypatch):
    monkeypatch.setattr(
        classes_services,
        "get_class_from_repo",
        Mock(return_value={"MALOP": "K11"})
    )
    monkeypatch.setattr(classes_services, "teacher_exists", Mock(return_value=True))
    monkeypatch.setattr(classes_services, "student_belongs_to_class", Mock(return_value=False))
    update = Mock()
    monkeypatch.setattr(classes_services, "update_class_from_repo", update)

    with pytest.raises(InvalidInputError, match="student in this class"):
        classes_services.update_class(
            Mock(),
            ClassCreate(MALOP="K11", TENLOP="Class", TRGLOP="K1201")
        )

    update.assert_not_called()


def test_transferring_class_leader_clears_old_leader_inside_transaction(monkeypatch):
    student = StudentCreate(
        MAHV="K1101",
        HO="Nguyen",
        TEN="An",
        NGSINH=date(2000, 1, 1),
        GIOITINH="Nam",
        MALOP="K12"
    )
    monkeypatch.setattr(
        students_services,
        "get_student_from_repo",
        Mock(return_value={
            "HO": "Nguyen",
            "TEN": "An",
            "NGSINH": date(2000, 1, 1),
            "GIOITINH": "Nam",
            "MALOP": "K11"
        })
    )
    monkeypatch.setattr(students_services, "get_class_from_repo", Mock(return_value={}))
    clear = Mock()
    update = Mock(return_value=1)
    monkeypatch.setattr(students_services, "clear_class_leader_from_repo", clear)
    monkeypatch.setattr(students_services, "update_student_from_repo", update)
    db = Mock()

    students_services.update_student(db, student)

    assert clear.call_args == call(db, "K1101")
    assert update.call_args == call(db, student)
    db.commit.assert_called_once()


def test_teacher_validation_accepts_valid_optional_profile_fields():
    teacher = TeacherCreate(
        MAGV="GV01",
        HOTEN="Teacher",
        HOCVI=None,
        NGSINH=date(1980, 1, 1),
        NGVL=date(2010, 1, 1),
        MUCLUONG=Decimal("15000000")
    )

    teachers_services._validate_teacher(teacher)
