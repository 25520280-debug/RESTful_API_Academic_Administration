from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_live_api_checks
from run_live_api_checks import (
    EndpointCase,
    Result,
    _check_auth_and_roles,
    _catalog,
    _expected_summary,
    _json_default,
    _record_summary,
    _safe_error,
    _summary_matches,
    _test_exam_summary,
    _unavailable,
    build_postman_collection
)


def test_expected_summary_uses_latest_attempt_and_flags_failed_third_attempt():
    actual = _expected_summary([
        {"MAMH": "MH001", "LANTHI": 1, "DIEM": "4.00"},
        {"MAMH": "MH001", "LANTHI": 2, "DIEM": "8.00"},
        {"MAMH": "MH001", "LANTHI": 3, "DIEM": "4.50"},
        {"MAMH": "MH002", "LANTHI": 1, "DIEM": "9.00"}
    ])

    assert actual == {
        "DIEMTB": Decimal("6.75"),
        "XEPLOAI": "K",
        "GHICHU": "Cấm thi"
    }


def test_expected_summary_is_null_without_exam_results():
    assert _expected_summary([]) == {
        "DIEMTB": None,
        "XEPLOAI": None,
        "GHICHU": None
    }


def test_postman_collection_has_no_auth_values_or_filled_credentials():
    collection = build_postman_collection({
        "paths": {
            "/auth/login": {
                "post": {
                    "operationId": "login",
                    "requestBody": {
                        "content": {
                            "application/x-www-form-urlencoded": {
                                "schema": {"$ref": "#/components/schemas/Login"}
                            }
                        }
                    }
                }
            },
            "/students/{student_id}": {
                "get": {
                    "operationId": "get_student",
                    "parameters": [
                        {
                            "name": "include",
                            "in": "query",
                            "required": True
                        }
                    ]
                }
            }
        }
    })

    login_request = collection["item"][0]["request"]
    student_request = collection["item"][1]["request"]
    assert all(
        header["key"].lower() != "authorization"
        for item in collection["item"]
        for header in item["request"]["header"]
    )
    assert login_request["body"]["urlencoded"] == [
        {"key": "TENDANGNHAP", "value": "", "type": "text"},
        {"key": "MATKHAU", "value": "", "type": "text"}
    ]
    assert student_request["url"] == (
        "{{api_base}}/students/{{student_id}}?include={{include}}"
    )
    assert all(
        value["value"] == ""
        for value in collection["variable"]
        if value["key"] != "api_base"
    )


def test_safe_error_redacts_database_credentials_and_bearer_values():
    error = Exception("UID=database-user;PWD=database-pass Bearer eyJhbGci")

    assert _safe_error(error) == (
        "UID=[redacted];PWD=[redacted] Bearer [redacted]"
    )


def test_auth_setup_returns_giaovu_token_for_protected_route_checks():
    class FakeClient:
        login_attempts = 0
        registration_attempts = 0

        def request(self, method, path, **kwargs):
            if method == "POST" and path == "/auth/register":
                self.registration_attempts += 1
                return (201 if self.registration_attempts == 1 else 409), None
            if method == "POST" and path == "/auth/login":
                self.login_attempts += 1
                if self.login_attempts == 1:
                    return 400, {"detail": "inactive"}
                return 200, {"access_token": "teacher-token"}
            if method == "PATCH" and path.endswith("/activate"):
                return 200, {"message": "activated"}
            raise AssertionError(f"Unexpected request: {method} {path}")

    client = FakeClient()
    results: list[Result] = []

    username, token = _check_auth_and_roles(client, results, "admin-token")

    assert username is not None
    assert username.startswith("it_gv_")
    assert token == "teacher-token"
    assert any(row.role == "GiaoVu" and row.actual == "200" for row in results)


def test_catalog_uses_teaching_assignments_field_and_continues_after_failure():
    class FakeClient:
        paths = []

        def request(self, method, path, **kwargs):
            self.paths.append(path)
            if path == "/classes/":
                return 503, {"detail": "unavailable"}
            keys = {
                "/students/": "students",
                "/departments/": "departments",
                "/teachers/": "teachers",
                "/subjects/": "subjects",
                "/prerequisites/": "prerequisites",
                "/teaching-assignments/": "teaching_assignments",
                "/exam-results/": "exam_results"
            }
            return 200, {keys[path]: []}

    client = FakeClient()
    results: list[Result] = []

    catalog = _catalog(client, results, "admin-token")

    assert len(client.paths) == 8
    assert catalog["classes"] is None
    assert catalog["teaching_assignments"] == []
    assert results[1].actual == "503"


def test_unavailable_delete_fixture_keeps_giaovu_forbidden_expectation():
    results: list[Result] = []
    _unavailable(
        results,
        EndpointCase("delete_exam", "DELETE", "/exam-results/1/1/1", 404),
        ("GiaoVu",)
    )

    assert results[0].expected == "HTTP 403"
    assert results[0].state == "CHƯA GỌI"


def test_summary_serialization_handles_decimal_and_date_values():
    serialized = json.dumps(
        {
            "DIEMTB": Decimal("6.75"),
            "NGTHI": date(2026, 12, 23)
        },
        default=_json_default,
        sort_keys=True
    )

    assert json.loads(serialized) == {
        "DIEMTB": "6.75",
        "NGTHI": "2026-12-23"
    }


def test_record_summary_serializes_decimal_and_checks_all_summary_fields():
    class FakeCursor:
        def execute(self, *_args):
            return self

        def fetchone(self):
            return (Decimal("6.75"), "K", None)

    class FakeConnection:
        def cursor(self):
            return FakeCursor()

    exam_rows = [
        {
            "MAMH": "MH001",
            "LANTHI": 1,
            "DIEM": Decimal("6.25"),
            "NGTHI": date(2026, 12, 20)
        },
        {
            "MAMH": "MH002",
            "LANTHI": 1,
            "DIEM": Decimal("7.25"),
            "NGTHI": date(2026, 12, 21)
        }
    ]
    results: list[Result] = []

    _record_summary(results, FakeConnection(), "summary_test", "HV001", exam_rows)

    result = results[0]
    assert result.passed
    assert json.loads(result.expected) == {
        "DIEMTB": "6.75",
        "XEPLOAI": "K",
        "GHICHU": None
    }
    assert json.loads(result.actual) == json.loads(result.expected)

    expected = {"DIEMTB": Decimal("6.75"), "XEPLOAI": "K", "GHICHU": None}
    assert _summary_matches(
        {"DIEMTB": Decimal("6.754"), "XEPLOAI": "K", "GHICHU": None},
        expected
    )
    assert not _summary_matches(
        {"DIEMTB": Decimal("6.75"), "XEPLOAI": "TB", "GHICHU": None},
        expected
    )
    assert not _summary_matches(
        {"DIEMTB": Decimal("6.75"), "XEPLOAI": "K", "GHICHU": "Cấm thi"},
        expected
    )


def test_exam_cleanup_continues_after_summary_verification_error(monkeypatch):
    class FakeClient:
        deleted_paths = []

        def request(self, method, path, **_kwargs):
            if method == "GET":
                return 200, {"exam_results": []}
            if method == "POST":
                return 201, {}
            if method == "DELETE":
                self.deleted_paths.append(path)
                return 200, {}
            raise AssertionError(f"Unexpected request: {method} {path}")

    summary_calls = 0

    def fail_after_second_summary(*_args):
        nonlocal summary_calls
        summary_calls += 1
        if summary_calls >= 2:
            raise TypeError("simulated Decimal serialization failure")

    monkeypatch.setattr(
        run_live_api_checks, "_record_summary", fail_after_second_summary
    )
    client = FakeClient()
    results: list[Result] = []
    catalog = {
        "students": [{"MAHV": "HV001", "MALOP": "L01"}],
        "teaching_assignments": [
            {
                "MALOP": "L01",
                "MAMH": "MH001",
                "DENNGAY": date.today().isoformat()
            }
        ],
        "exam_results": []
    }

    with pytest.raises(TypeError, match="simulated Decimal serialization"):
        _test_exam_summary(client, results, catalog, "admin-token", object())

    assert client.deleted_paths == [
        "/exam-results/HV001/MH001/2",
        "/exam-results/HV001/MH001/1"
    ]
    assert sum(row.actual == "ERROR" for row in results) == 2
