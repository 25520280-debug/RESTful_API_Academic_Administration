"""Kiểm thử API đang chạy, không lưu mật khẩu hoặc token."""

from __future__ import annotations

import getpass
import json
import os
import re
import secrets
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

BASE_URL = "http://127.0.0.1:8000"
EXPECTED_DATABASE = "QuanLyGiaoVu_Test"
COLLECTION_PATH = Path(__file__).with_name(
    "AcademicAdministration.postman_collection.json"
)
REPORT_PATH = Path(__file__).with_name("live_api_test_report.txt")


@dataclass
class Result:
    operation_id: str
    method: str
    path: str
    role: str
    expected: str
    actual: str
    note: str = ""
    matches: bool | None = None

    @property
    def passed(self) -> bool:
        if self.matches is not None:
            return self.matches
        return self.actual == self.expected

    @property
    def state(self) -> str:
        if self.actual == "CHƯA GỌI":
            return "CHƯA GỌI"
        return "PASS" if self.passed else "FAIL"


@dataclass
class EndpointCase:
    operation_id: str
    method: str
    path: str
    expected_admin: int
    params: dict[str, Any] | None = None
    json_body: dict[str, Any] | None = None
    note: str = ""
    fixture_ready: bool = True


class FixtureUnavailableError(RuntimeError):
    """Thiếu fixture an toàn cho riêng một nhóm kiểm thử."""


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def request(
            self,
            method: str,
            path: str,
            *,
            token: str | None = None,
            params: dict[str, Any] | None = None,
            form: dict[str, Any] | None = None,
            json_body: dict[str, Any] | None = None
    ) -> tuple[int, Any]:
        url = f"{self.base_url}{path}"
        if params:
            query = urlencode({
                key: value
                for key, value in params.items()
                if value is not None
            })
            if query:
                url += "?" + query

        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        data = None
        if form is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            data = urlencode(form).encode("utf-8")
        elif json_body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(json_body).encode("utf-8")

        request = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=20) as response:
                return response.status, _decode_body(response.read())
        except HTTPError as error:
            return error.code, _decode_body(error.read())
        except (URLError, TimeoutError) as error:
            raise RuntimeError(
                f"API connection failed ({type(error).__name__})."
            ) from error


def _decode_body(raw: bytes) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def build_postman_collection(spec: dict[str, Any]) -> dict[str, Any]:
    """Tạo collection đủ route nhưng không nhúng giá trị bí mật."""
    items = []
    path_variables: set[str] = set()
    for path, operations in spec.get("paths", {}).items():
        for method, operation in operations.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue

            postman_path = path
            for name in _path_variables(path):
                path_variables.add(name)
                postman_path = postman_path.replace(
                    "{" + name + "}", f"{{{{{name}}}}}"
                )
            query = "&".join(
                f"{quote(parameter['name'])}={{{{{parameter['name']}}}}}"
                for parameter in operation.get("parameters", [])
                if parameter.get("in") == "query"
                and parameter.get("required") is True
            )
            url = "{{api_base}}" + postman_path
            if query:
                url += "?" + query

            request: dict[str, Any] = {
                "method": method.upper(),
                "header": [],
                "url": url
            }
            content = operation.get("requestBody", {}).get("content", {})
            if "application/json" in content:
                request["header"].append({
                    "key": "Content-Type",
                    "value": "application/json"
                })
                request["body"] = {
                    "mode": "raw",
                    "raw": "{}",
                    "options": {"raw": {"language": "json"}}
                }
            elif "application/x-www-form-urlencoded" in content:
                request["header"].append({
                    "key": "Content-Type",
                    "value": "application/x-www-form-urlencoded"
                })
                fields = (
                    ["TENDANGNHAP", "MATKHAU"]
                    if path in {"/auth/login", "/auth/register"}
                    else []
                )
                request["body"] = {
                    "mode": "urlencoded",
                    "urlencoded": [
                        {"key": field, "value": "", "type": "text"}
                        for field in fields
                    ]
                }

            items.append({
                "name": f"{method.upper()} {path}",
                "request": request,
                "response": []
            })

    return {
        "info": {
            "name": "AcademicAdministration API",
            "description": (
                "Route lấy từ OpenAPI; collection không chứa credentials "
                "hoặc Authorization header."
            ),
            "schema": (
                "https://schema.getpostman.com/json/collection/v2.1.0/"
                "collection.json"
            )
        },
        "variable": [
            {"key": "api_base", "value": BASE_URL},
            *[
                {"key": name, "value": ""}
                for name in sorted(path_variables)
            ]
        ],
        "item": items
    }


def _path_variables(path: str) -> list[str]:
    return [
        part.split("}", 1)[0]
        for part in path.split("{")[1:]
        if "}" in part
    ]


def _safe_error(error: Exception) -> str:
    text = str(error)
    text = re.sub(
        r"(?i)(PWD|PASSWORD|UID|USER ID)=([^;\s]+)",
        r"\1=[redacted]",
        text
    )
    return re.sub(
        r"(?i)(Bearer\s+)[A-Za-z0-9._~-]+",
        r"\1[redacted]",
        text
    )


def _add_result(
        results: list[Result],
        operation_id: str,
        method: str,
        path: str,
        role: str,
        expected: int | str,
        actual: int | str,
        note: str = "",
        matches: bool | None = None
) -> None:
    results.append(Result(
        operation_id=operation_id,
        method=method,
        path=path,
        role=role,
        expected=str(expected),
        actual=str(actual),
        note=note,
        matches=matches
    ))


def _call(
        client: ApiClient,
        results: list[Result],
        case: EndpointCase,
        *,
        role: str,
        token: str | None,
        expected: int | None = None
) -> tuple[int | None, Any]:
    expected_status = case.expected_admin if expected is None else expected
    try:
        status, body = client.request(
            case.method,
            case.path,
            token=token,
            params=case.params,
            json_body=case.json_body
        )
    except RuntimeError as error:
        _add_result(
            results, case.operation_id, case.method, case.path, role,
            expected_status, "ERROR", _safe_error(error), matches=False
        )
        return None, None

    _add_result(
        results, case.operation_id, case.method, case.path, role,
        expected_status, status, case.note
    )
    return status, body


def _unavailable(
        results: list[Result],
        case: EndpointCase,
        roles: tuple[str, ...],
        reason: str | None = None
) -> None:
    note = reason or case.note or "Required fixture was not available."
    for role in roles:
        expected_status = (
            403
            if role == "GiaoVu" and case.method == "DELETE"
            else case.expected_admin
        )
        _add_result(
            results, case.operation_id, case.method, case.path, role,
            f"HTTP {expected_status}",
            "CHƯA GỌI",
            note,
            matches=False
        )


def _rows(body: Any, key: str) -> list[dict[str, Any]]:
    if not isinstance(body, dict) or not isinstance(body.get(key), list):
        raise ValueError(f"Response is missing list field '{key}'.")
    return body[key]


def _catalog(
        client: ApiClient,
        results: list[Result],
        admin_token: str
) -> dict[str, list[dict[str, Any]] | None]:
    sources = (
        ("/students/", "students", "get_students_students__get"),
        ("/classes/", "classes", "get_classes_classes__get"),
        ("/departments/", "departments", "get_departments_departments__get"),
        ("/teachers/", "teachers", "get_teachers_teachers__get"),
        ("/subjects/", "subjects", "get_subjects_subjects__get"),
        ("/prerequisites/", "prerequisites", "get_prerequisites_prerequisites__get"),
        (
            "/teaching-assignments/",
            "teaching_assignments",
            "get_assignments_teaching_assignments__get"
        ),
        ("/exam-results/", "exam_results", "get_exam_results_exam_results__get")
    )
    catalog: dict[str, list[dict[str, Any]] | None] = {}
    for path, key, operation_id in sources:
        case = EndpointCase(
            operation_id, "GET", path, 200,
            {"skip": 0, "limit": 100},
            note="Catalog read for request fixtures."
        )
        status, body = _call(
            client, results, case, role="Admin", token=admin_token
        )
        if status != 200:
            catalog[key] = None
            continue
        try:
            catalog[key] = _rows(body, key)
        except ValueError as error:
            catalog[key] = None
            _add_result(
                results, operation_id, "GET", path, "Admin",
                f"response list field '{key}'",
                "HTTP 200 but response field missing",
                str(error),
                matches=False
            )
    return catalog


def _sample(
        catalog: dict[str, list[dict[str, Any]] | None],
        key: str
) -> dict[str, Any] | None:
    rows = catalog.get(key)
    return rows[0] if rows else None


def _value(row: dict[str, Any] | None, key: str, fallback: str) -> str:
    value = row.get(key) if row else None
    return str(value) if value is not None else fallback


def _new_code(length: int, values: list[str]) -> str:
    known = set(values)
    while True:
        candidate = "".join(
            secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
            for _ in range(length)
        )
        if candidate not in known:
            return candidate


def _map_fields(
        row: dict[str, Any] | None,
        mapping: dict[str, str],
        required: tuple[str, ...]
) -> dict[str, Any] | None:
    if row is None or any(row.get(name) is None for name in required):
        return None
    return {
        parameter: row[source]
        for parameter, source in mapping.items()
        if row.get(source) is not None
    }


def _missing_case(
        operation_id: str,
        method: str,
        path: str,
        expected: int,
        fixture: str
) -> EndpointCase:
    return EndpointCase(
        operation_id, method, path, expected,
        note=f"Fixture unavailable: {fixture}.",
        fixture_ready=False
    )


def _read_cases(
        catalog: dict[str, list[dict[str, Any]] | None]
) -> list[EndpointCase]:
    student = _sample(catalog, "students")
    class_row = _sample(catalog, "classes")
    department = _sample(catalog, "departments")
    teacher = _sample(catalog, "teachers")
    subject = _sample(catalog, "subjects")
    prerequisite = _sample(catalog, "prerequisites")
    assignment = _sample(catalog, "teaching_assignments")
    exam_result = _sample(catalog, "exam_results")
    prerequisite_subject = (
        prerequisite.get("MAMH") if prerequisite else
        subject.get("MAMH") if subject else
        "NOTEXIST"
    )

    return [
        EndpointCase("get_students_students__get", "GET", "/students/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_students_students_search_get", "GET", "/students/search", 200, {"name": _value(student, "TEN", "__no_match__")}),
        EndpointCase("get_student_students__student_id__get", "GET", f"/students/{_value(student, 'MAHV', 'ZZ999')}", 200 if student else 404),
        EndpointCase("get_classes_classes__get", "GET", "/classes/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_classes_endpoint_classes_search_get", "GET", "/classes/search", 200, {"keyword": _value(class_row, "TENLOP", "__no_match__")}),
        EndpointCase("get_class_classes__class_id__get", "GET", f"/classes/{_value(class_row, 'MALOP', 'ZZZ')}", 200 if class_row else 404),
        EndpointCase("get_departments_departments__get", "GET", "/departments/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_departments_endpoint_departments_search_get", "GET", "/departments/search", 200, {"keyword": _value(department, "TENKHOA", "__no_match__")}),
        EndpointCase("get_department_departments__department_id__get", "GET", f"/departments/{_value(department, 'MAKHOA', 'ZZZZ')}", 200 if department else 404),
        EndpointCase("get_teachers_teachers__get", "GET", "/teachers/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_teachers_endpoint_teachers_search_get", "GET", "/teachers/search", 200, {"keyword": _value(teacher, "HOTEN", "__no_match__")}),
        EndpointCase("get_teacher_teachers__teacher_id__get", "GET", f"/teachers/{_value(teacher, 'MAGV', 'ZZ99')}", 200 if teacher else 404),
        EndpointCase("get_subjects_subjects__get", "GET", "/subjects/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_subjects_endpoint_subjects_search_get", "GET", "/subjects/search", 200, {"keyword": _value(subject, "TENMH", "__no_match__")}),
        EndpointCase("get_subject_subjects__subject_id__get", "GET", f"/subjects/{_value(subject, 'MAMH', 'NOTEXIST')}", 200 if subject else 404),
        EndpointCase("get_prerequisites_prerequisites__get", "GET", "/prerequisites/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_prerequisites_prerequisites_search_get", "GET", "/prerequisites/search", 200, {"skip": 0, "limit": 1}),
        EndpointCase("get_subject_prerequisites_prerequisites__subject_id__get", "GET", f"/prerequisites/{prerequisite_subject}", 200 if prerequisite or subject else 404),
        EndpointCase("get_assignments_teaching_assignments__get", "GET", "/teaching-assignments/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_assignments_teaching_assignments_search_get", "GET", "/teaching-assignments/search", 200, {"skip": 0, "limit": 1}),
        EndpointCase("get_assignment_teaching_assignments__class_id___subject_id__get", "GET", f"/teaching-assignments/{_value(assignment, 'MALOP', 'ZZZ')}/{_value(assignment, 'MAMH', 'NOTEXIST')}", 200 if assignment else 404),
        EndpointCase("overview_statistics_overview_get", "GET", "/statistics/overview", 200),
        EndpointCase("students_by_class_statistics_students_by_class_get", "GET", "/statistics/students-by-class", 200),
        EndpointCase("exam_result_statistics_statistics_exam_results_get", "GET", "/statistics/exam-results", 200),
        EndpointCase("average_scores_statistics_average_scores_get", "GET", "/statistics/average-scores", 200),
        EndpointCase("get_exam_results_exam_results__get", "GET", "/exam-results/", 200, {"skip": 0, "limit": 1}),
        EndpointCase("search_exam_results_exam_results_search_get", "GET", "/exam-results/search", 200, {"skip": 0, "limit": 1}),
        EndpointCase("get_exam_result_exam_results__student_id___subject_id___attempt__get", "GET", f"/exam-results/{_value(exam_result, 'MAHV', 'ZZ999')}/{_value(exam_result, 'MAMH', 'NOTEXIST')}/{_value(exam_result, 'LANTHI', '1')}", 200 if exam_result else 404)
    ]


def _write_cases(
        catalog: dict[str, list[dict[str, Any]] | None]
) -> list[EndpointCase]:
    cases: list[EndpointCase] = []

    def unavailable_group(
            operation_ids: tuple[str, str, str],
            paths: tuple[str, str, str],
            fixture: str
    ) -> None:
        cases.extend([
            _missing_case(operation_ids[0], "POST", paths[0], 409, fixture),
            _missing_case(operation_ids[1], "PUT", paths[1], 404, fixture),
            _missing_case(operation_ids[2], "DELETE", paths[2], 404, fixture)
        ])

    student = _sample(catalog, "students")
    student_fields = _map_fields(
        student,
        {
            "mahv": "MAHV", "ho": "HO", "ten": "TEN",
            "ngsinh": "NGSINH", "gioitinh": "GIOITINH", "malop": "MALOP"
        },
        ("MAHV", "HO", "TEN", "NGSINH", "GIOITINH", "MALOP")
    )
    if student and student_fields:
        missing_student = _new_code(
            5, [str(row["MAHV"]) for row in catalog["students"] or []]
        )
        cases.extend([
            EndpointCase("post_student_students__post", "POST", "/students/", 409, student_fields, note="Duplicate existing student."),
            EndpointCase("put_student_students__put", "PUT", "/students/", 404, dict(student_fields, mahv=missing_student), note="Missing student update."),
            EndpointCase("delete_student_by_id_students__student_id__delete", "DELETE", f"/students/{missing_student}", 404, note="Missing student delete.")
        ])
    else:
        unavailable_group(
            (
                "post_student_students__post", "put_student_students__put",
                "delete_student_by_id_students__student_id__delete"
            ),
            ("/students/", "/students/", "/students/ZZ999"),
            "students"
        )

    class_row = _sample(catalog, "classes")
    class_fields = _map_fields(
        class_row,
        {"malop": "MALOP", "tenlop": "TENLOP", "trglop": "TRGLOP", "magvcn": "MAGVCN"},
        ("MALOP", "TENLOP")
    )
    if class_row and class_fields:
        missing_class = _new_code(
            3, [str(row["MALOP"]) for row in catalog["classes"] or []]
        )
        cases.extend([
            EndpointCase("post_class_classes__post", "POST", "/classes/", 409, class_fields, note="Duplicate existing class."),
            EndpointCase("put_class_classes__put", "PUT", "/classes/", 404, {"malop": missing_class, "tenlop": class_row["TENLOP"]}, note="Missing class update."),
            EndpointCase("delete_class_endpoint_classes__class_id__delete", "DELETE", f"/classes/{missing_class}", 404, note="Missing class delete.")
        ])
    else:
        unavailable_group(
            ("post_class_classes__post", "put_class_classes__put", "delete_class_endpoint_classes__class_id__delete"),
            ("/classes/", "/classes/", "/classes/ZZZ"),
            "classes"
        )

    department = _sample(catalog, "departments")
    department_fields = _map_fields(
        department,
        {"makhoa": "MAKHOA", "tenkhoa": "TENKHOA", "ngtlap": "NGTLAP", "trgkhoa": "TRGKHOA"},
        ("MAKHOA", "TENKHOA")
    )
    if department and department_fields:
        missing_department = _new_code(
            4, [str(row["MAKHOA"]) for row in catalog["departments"] or []]
        )
        cases.extend([
            EndpointCase("post_department_departments__post", "POST", "/departments/", 409, department_fields, note="Duplicate existing department."),
            EndpointCase("put_department_departments__put", "PUT", "/departments/", 404, {"makhoa": missing_department, "tenkhoa": department["TENKHOA"]}, note="Missing department update."),
            EndpointCase("delete_department_endpoint_departments__department_id__delete", "DELETE", f"/departments/{missing_department}", 404, note="Missing department delete.")
        ])
    else:
        unavailable_group(
            ("post_department_departments__post", "put_department_departments__put", "delete_department_endpoint_departments__department_id__delete"),
            ("/departments/", "/departments/", "/departments/ZZZZ"),
            "departments"
        )

    teacher = _sample(catalog, "teachers")
    teacher_fields = _map_fields(
        teacher,
        {
            "magv": "MAGV", "hoten": "HOTEN", "hocvi": "HOCVI",
            "hocham": "HOCHAM", "gioitinh": "GIOITINH", "ngsinh": "NGSINH",
            "ngvl": "NGVL", "heso": "HESO", "mucluong": "MUCLUONG",
            "makhoa": "MAKHOA"
        },
        ("MAGV", "HOTEN")
    )
    if teacher and teacher_fields:
        missing_teacher = _new_code(
            4, [str(row["MAGV"]) for row in catalog["teachers"] or []]
        )
        cases.extend([
            EndpointCase("post_teacher_teachers__post", "POST", "/teachers/", 409, teacher_fields, note="Duplicate existing teacher."),
            EndpointCase("put_teacher_teachers__put", "PUT", "/teachers/", 404, {"magv": missing_teacher, "hoten": teacher["HOTEN"]}, note="Missing teacher update."),
            EndpointCase("delete_teacher_endpoint_teachers__teacher_id__delete", "DELETE", f"/teachers/{missing_teacher}", 404, note="Missing teacher delete.")
        ])
    else:
        unavailable_group(
            ("post_teacher_teachers__post", "put_teacher_teachers__put", "delete_teacher_endpoint_teachers__teacher_id__delete"),
            ("/teachers/", "/teachers/", "/teachers/ZZ99"),
            "teachers"
        )

    subject = _sample(catalog, "subjects")
    subject_fields = _map_fields(
        subject,
        {"mamh": "MAMH", "tenmh": "TENMH", "tclt": "TCLT", "tcth": "TCTH", "makhoa": "MAKHOA"},
        ("MAMH", "TENMH")
    )
    if subject and subject_fields:
        missing_subject = _new_code(
            10, [str(row["MAMH"]) for row in catalog["subjects"] or []]
        )
        cases.extend([
            EndpointCase("post_subject_subjects__post", "POST", "/subjects/", 409, subject_fields, note="Duplicate existing subject."),
            EndpointCase("put_subject_subjects__put", "PUT", "/subjects/", 404, {"mamh": missing_subject, "tenmh": subject["TENMH"]}, note="Missing subject update."),
            EndpointCase("delete_subject_endpoint_subjects__subject_id__delete", "DELETE", f"/subjects/{missing_subject}", 404, note="Missing subject delete.")
        ])
    else:
        unavailable_group(
            ("post_subject_subjects__post", "put_subject_subjects__put", "delete_subject_endpoint_subjects__subject_id__delete"),
            ("/subjects/", "/subjects/", "/subjects/NOTEXIST"),
            "subjects"
        )

    prerequisite_rows = catalog.get("prerequisites")
    prerequisite = _sample(catalog, "prerequisites")
    if prerequisite and prerequisite.get("MAMH") and prerequisite.get("MAMH_TRUOC"):
        cases.append(EndpointCase(
            "post_prerequisite_prerequisites__post", "POST", "/prerequisites/",
            409,
            {"mamh": prerequisite["MAMH"], "mamh_truoc": prerequisite["MAMH_TRUOC"]},
            note="Duplicate existing prerequisite relation."
        ))
    else:
        cases.append(_missing_case(
            "post_prerequisite_prerequisites__post", "POST", "/prerequisites/",
            409, "prerequisites"
        ))
    subject_rows = catalog.get("subjects")
    subject_ids = [
        str(row["MAMH"]) for row in subject_rows or [] if row.get("MAMH")
    ]
    existing_pairs = {
        (row.get("MAMH"), row.get("MAMH_TRUOC"))
        for row in prerequisite_rows or []
    }
    absent_pair = next(
        (
            (left, right)
            for left in subject_ids
            for right in subject_ids
            if left != right and (left, right) not in existing_pairs
        ),
        None
    )
    if absent_pair and subject_rows is not None and prerequisite_rows is not None:
        new_pair = (
            (prerequisite["MAMH"], prerequisite["MAMH_TRUOC"])
            if prerequisite else (subject_ids[0], subject_ids[1])
        )
        cases.extend([
            EndpointCase(
                "put_prerequisite_prerequisites__put", "PUT",
                "/prerequisites/", 404,
                {
                    "old_mamh": absent_pair[0],
                    "old_mamh_truoc": absent_pair[1],
                    "mamh": new_pair[0],
                    "mamh_truoc": new_pair[1]
                },
                note="Missing old prerequisite relation."
            ),
            EndpointCase(
                "delete_prerequisite_endpoint_prerequisites__delete", "DELETE",
                "/prerequisites/", 404,
                {"mamh": absent_pair[0], "mamh_truoc": absent_pair[1]},
                note="Missing prerequisite relation."
            )
        ])
    else:
        cases.extend([
            _missing_case("put_prerequisite_prerequisites__put", "PUT", "/prerequisites/", 404, "subjects/prerequisites"),
            _missing_case("delete_prerequisite_endpoint_prerequisites__delete", "DELETE", "/prerequisites/", 404, "subjects/prerequisites")
        ])

    assignment = _sample(catalog, "teaching_assignments")
    assignment_fields = _map_fields(
        assignment,
        {
            "malop": "MALOP", "mamh": "MAMH", "magv": "MAGV",
            "hocky": "HOCKY", "nam": "NAM", "tungay": "TUNGAY",
            "denngay": "DENNGAY"
        },
        ("MALOP", "MAMH", "HOCKY", "NAM", "TUNGAY", "DENNGAY")
    )
    if assignment and assignment_fields:
        existing_class_ids = [
            str(row["MALOP"])
            for row in catalog.get("classes") or []
            if row.get("MALOP")
        ]
        missing_class = _new_code(3, existing_class_ids)
        cases.extend([
            EndpointCase("post_assignment_teaching_assignments__post", "POST", "/teaching-assignments/", 409, assignment_fields, note="Duplicate existing assignment."),
            EndpointCase("put_assignment_teaching_assignments__put", "PUT", "/teaching-assignments/", 404, dict(assignment_fields, malop=missing_class), note="Missing teaching assignment update."),
            EndpointCase("delete_assignment_endpoint_teaching_assignments__class_id___subject_id__delete", "DELETE", f"/teaching-assignments/{missing_class}/{assignment['MAMH']}", 404, note="Missing teaching assignment delete.")
        ])
    else:
        unavailable_group(
            (
                "post_assignment_teaching_assignments__post",
                "put_assignment_teaching_assignments__put",
                "delete_assignment_endpoint_teaching_assignments__class_id___subject_id__delete"
            ),
            (
                "/teaching-assignments/", "/teaching-assignments/",
                "/teaching-assignments/ZZZ/NOTEXIST"
            ),
            "teaching_assignments"
        )

    exam_result = _sample(catalog, "exam_results")
    if exam_result:
        cases.append(EndpointCase(
            "post_exam_result_exam_results__post", "POST", "/exam-results/",
            409,
            json_body={
                "MAHV": exam_result["MAHV"],
                "MAMH": exam_result["MAMH"],
                "LANTHI": exam_result["LANTHI"],
                "NGTHI": str(exam_result["NGTHI"])[:10],
                "DIEM": str(exam_result["DIEM"])
            },
            note="Duplicate existing exam attempt."
        ))
    else:
        cases.append(_missing_case(
            "post_exam_result_exam_results__post", "POST", "/exam-results/",
            409, "exam_results"
        ))
    students = catalog.get("students")
    subjects = catalog.get("subjects")
    if students and subjects:
        missing_student = _new_code(
            5, [str(row["MAHV"]) for row in students if row.get("MAHV")]
        )
        path = f"/exam-results/{missing_student}/{subjects[0]['MAMH']}/1"
        cases.extend([
            EndpointCase(
                "put_exam_result_exam_results__student_id___subject_id___attempt__put",
                "PUT", path, 404,
                json_body={"NGTHI": "2099-01-01", "DIEM": "6.00"},
                note="Missing student exam update."
            ),
            EndpointCase(
                "delete_exam_result_endpoint_exam_results__student_id___subject_id___attempt__delete",
                "DELETE", path, 404,
                note="Missing student exam delete."
            )
        ])
    else:
        cases.extend([
            _missing_case("put_exam_result_exam_results__student_id___subject_id___attempt__put", "PUT", "/exam-results/ZZ999/NOTEXIST/1", 404, "students/subjects"),
            _missing_case("delete_exam_result_endpoint_exam_results__student_id___subject_id___attempt__delete", "DELETE", "/exam-results/ZZ999/NOTEXIST/1", 404, "students/subjects")
        ])
    return cases


def _check_routes(
        client: ApiClient,
        results: list[Result],
        catalog: dict[str, list[dict[str, Any]] | None],
        admin_token: str,
        teacher_token: str | None
) -> None:
    tokens = {"Admin": admin_token}
    if teacher_token:
        tokens["GiaoVu"] = teacher_token
    roles = tuple(tokens)

    for case in _read_cases(catalog):
        for role, token in tokens.items():
            _call(client, results, case, role=role, token=token)

    account_list = EndpointCase(
        "get_accounts_endpoint_accounts__get", "GET", "/accounts/", 200,
        {"skip": 0, "limit": 10}
    )
    for role, token in tokens.items():
        status, body = _call(
            client, results, account_list, role=role, token=token,
            expected=200 if role == "Admin" else 403
        )
        if status == 200:
            try:
                account_rows = _rows(body, "accounts")
            except ValueError as error:
                _add_result(
                    results, "account_response_shape", "GET", "/accounts/",
                    role, "list field 'accounts'", "missing field", str(error),
                    matches=False
                )
            else:
                if any("MATKHAU" in row for row in account_rows):
                    _add_result(
                        results, "account_password_redaction", "GET",
                        "/accounts/", role, "no MATKHAU field",
                        "MATKHAU exposed",
                        "API returned account password field.",
                        matches=False
                    )

    for action, operation_id in (
        ("activate", "activate_account_endpoint_accounts__username__activate_patch"),
        ("deactivate", "deactivate_account_endpoint_accounts__username__deactivate_patch")
    ):
        missing_user = "missing_" + secrets.token_hex(8)
        case = EndpointCase(
            operation_id, "PATCH",
            f"/accounts/{missing_user}/{action}", 404,
            note="Missing account; check role guard and 404 mapping."
        )
        for role, token in tokens.items():
            _call(
                client, results, case, role=role, token=token,
                expected=404 if role == "Admin" else 403
            )

    for case in _write_cases(catalog):
        if not case.fixture_ready:
            _unavailable(results, case, roles)
            if teacher_token is None:
                _unavailable(results, case, ("GiaoVu",), "No GiaoVu token.")
            continue
        for role, token in tokens.items():
            expected = (
                403
                if role == "GiaoVu" and case.method == "DELETE"
                else case.expected_admin
            )
            _call(
                client, results, case, role=role, token=token,
                expected=expected
            )


def _check_coverage(
        spec: dict[str, Any],
        results: list[Result]
) -> None:
    seen = {(row.operation_id, row.role) for row in results}
    for path, operations in spec.get("paths", {}).items():
        for method, operation in operations.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            operation_id = operation.get("operationId", f"{method} {path}")
            roles = (
                ("public",)
                if operation_id == "register_auth_register_post"
                else ("Admin", "GiaoVu")
            )
            for role in roles:
                if (operation_id, role) not in seen:
                    _add_result(
                        results, operation_id, method.upper(), path, role,
                        "endpoint called", "CHƯA GỌI",
                        "Endpoint could not be exercised in this run.",
                        matches=False
                    )


def _read_student_summary(
        connection: Any,
        student_id: str
) -> dict[str, Any]:
    row = connection.cursor().execute(
        "SELECT DIEMTB, XEPLOAI, GHICHU "
        "FROM HOCVIEN WHERE MAHV = ?",
        student_id
    ).fetchone()
    if row is None:
        raise RuntimeError("Student summary query returned no row.")
    return {
        "DIEMTB": row[0],
        "XEPLOAI": row[1],
        "GHICHU": row[2]
    }


def _expected_summary(exam_rows: list[dict[str, Any]]) -> dict[str, Any]:
    latest: dict[str, dict[str, Any]] = {}
    prohibited = False
    for row in exam_rows:
        subject_id = row["MAMH"]
        current = latest.get(subject_id)
        if current is None or int(row["LANTHI"]) > int(current["LANTHI"]):
            latest[subject_id] = row
        if (
            int(row["LANTHI"]) == 3
            and Decimal(str(row["DIEM"])) < Decimal("5")
        ):
            prohibited = True

    if not latest:
        return {"DIEMTB": None, "XEPLOAI": None, "GHICHU": None}

    scores = [Decimal(str(row["DIEM"])) for row in latest.values()]
    average = sum(scores) / Decimal(len(scores))
    rounded = average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if average >= Decimal("9"):
        grade = "XS"
    elif average >= Decimal("8"):
        grade = "G"
    elif average >= Decimal("6.5"):
        grade = "K"
    elif average >= Decimal("5"):
        grade = "TB"
    else:
        grade = "Y"
    return {
        "DIEMTB": rounded,
        "XEPLOAI": grade,
        "GHICHU": "Cấm thi" if prohibited else None
    }


def _summary_matches(
        actual: dict[str, Any],
        expected: dict[str, Any]
) -> bool:
    actual_average = actual["DIEMTB"]
    expected_average = expected["DIEMTB"]
    average_matches = (
        actual_average is None
        if expected_average is None
        else actual_average is not None
        and Decimal(str(actual_average)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        == expected_average.quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )
    return (
        average_matches
        and actual["XEPLOAI"] == expected["XEPLOAI"]
        and actual["GHICHU"] == expected["GHICHU"]
    )


def _json_default(value: Any) -> str:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable."
    )


def _record_summary(
        results: list[Result],
        connection: Any,
        label: str,
        student_id: str,
        exam_rows: list[dict[str, Any]]
) -> None:
    expected = _expected_summary(exam_rows)
    actual = _read_student_summary(connection, student_id)
    matches = _summary_matches(actual, expected)
    _add_result(
        results, label, "SELECT", "HOCVIEN", "SQL Server",
        json.dumps(
            expected,
            ensure_ascii=False,
            sort_keys=True,
            default=_json_default
        ),
        json.dumps(
            {
                "DIEMTB": actual["DIEMTB"],
                "XEPLOAI": actual["XEPLOAI"],
                "GHICHU": actual["GHICHU"]
            },
            ensure_ascii=False,
            sort_keys=True,
            default=_json_default
        ),
        "Derived student summary after real SQL Server write.",
        matches=matches
    )


def _fetch_student_results(
        client: ApiClient,
        token: str,
        student_id: str
) -> list[dict[str, Any]]:
    status, body = client.request(
        "GET",
        "/exam-results/",
        token=token,
        params={"mahv": student_id, "skip": 0, "limit": 100}
    )
    if status != 200:
        raise RuntimeError(
            f"GET /exam-results/ for test student returned HTTP {status}."
        )
    return _rows(body, "exam_results")


def _exam_fixture(
        catalog: dict[str, list[dict[str, Any]] | None]
) -> tuple[dict[str, Any], dict[str, Any], date]:
    students = catalog.get("students")
    assignments = catalog.get("teaching_assignments")
    exam_rows = catalog.get("exam_results")
    if students is None or assignments is None or exam_rows is None:
        raise FixtureUnavailableError(
            "student, teaching_assignments, or exam_results catalog unavailable."
        )

    existing = {(row["MAHV"], row["MAMH"]) for row in exam_rows}
    for assignment in assignments:
        end = assignment.get("DENNGAY")
        if not end:
            continue
        end_date = date.fromisoformat(str(end)[:10])
        for student in students:
            if (
                student.get("MALOP") == assignment.get("MALOP")
                and (student.get("MAHV"), assignment.get("MAMH")) not in existing
            ):
                return (
                    student,
                    assignment,
                    max(date.today(), end_date) + timedelta(days=1)
                )
    raise FixtureUnavailableError(
        "No completed class/subject pair without prior exam attempts."
    )


def _test_exam_summary(
        client: ApiClient,
        results: list[Result],
        catalog: dict[str, list[dict[str, Any]] | None],
        token: str,
        connection: Any
) -> None:
    student, assignment, first_date = _exam_fixture(catalog)
    student_id = student["MAHV"]
    subject_id = assignment["MAMH"]
    path_base = f"/exam-results/{student_id}/{subject_id}"
    existing_rows = _fetch_student_results(client, token, student_id)
    if any(row.get("MAMH") == subject_id for row in existing_rows):
        raise FixtureUnavailableError(
            "Selected student/subject fixture already has exam attempts."
        )
    created: list[int] = []

    try:
        grades = (Decimal("3.00"), Decimal("4.00"), Decimal("4.50"))
        for attempt, score in enumerate(grades, start=1):
            exam_date = first_date + timedelta(days=attempt - 1)
            case = EndpointCase(
                "post_exam_result_exam_results__post",
                "POST",
                "/exam-results/",
                201,
                json_body={
                    "MAHV": student_id,
                    "MAMH": subject_id,
                    "LANTHI": attempt,
                    "NGTHI": exam_date.isoformat(),
                    "DIEM": str(score)
                },
                note=f"Create attempt {attempt} for summary verification."
            )
            status, _ = _call(
                client, results, case, role="Admin", token=token
            )
            if status != 201:
                return
            created.append(attempt)
            rows = existing_rows + [
                {
                    "MAHV": student_id,
                    "MAMH": subject_id,
                    "LANTHI": number,
                    "NGTHI": (first_date + timedelta(days=number - 1)).isoformat(),
                    "DIEM": str(grades[number - 1])
                }
                for number in created
            ]
            _record_summary(
                results, connection, f"summary_after_add_{attempt}",
                student_id, rows
            )

        update_date = first_date + timedelta(days=2)
        update_case = EndpointCase(
            "put_exam_result_exam_results__student_id___subject_id___attempt__put",
            "PUT",
            f"{path_base}/3",
            200,
            json_body={"NGTHI": update_date.isoformat(), "DIEM": "8.00"},
            note="Update latest attempt and check recomputed summary."
        )
        update_status, _ = _call(
            client, results, update_case, role="Admin", token=token
        )
        if update_status == 200:
            updated_rows = existing_rows + [
                {
                    "MAHV": student_id,
                    "MAMH": subject_id,
                    "LANTHI": attempt,
                    "NGTHI": (
                        update_date.isoformat()
                        if attempt == 3
                        else (first_date + timedelta(days=attempt - 1)).isoformat()
                    ),
                    "DIEM": score
                }
                for attempt, score in (
                    (1, "3.00"), (2, "4.00"), (3, "8.00")
                )
            ]
            _record_summary(
                results, connection, "summary_after_update_3",
                student_id, updated_rows
            )
    finally:
        for attempt in reversed(created.copy()):
            delete_case = EndpointCase(
                "delete_exam_result_endpoint_teardown",
                "DELETE",
                f"{path_base}/{attempt}",
                200,
                note="Remove this run's test attempt, newest first."
            )
            status, _ = _call(
                client, results, delete_case, role="Admin", token=token
            )
            if status != 200:
                break
            created.remove(attempt)
            try:
                current_rows = _fetch_student_results(
                    client, token, student_id
                )
                _record_summary(
                    results, connection, f"summary_after_delete_{attempt}",
                    student_id, current_rows
                )
            except Exception as error:
                _add_result(
                    results,
                    f"summary_after_delete_{attempt}",
                    "SELECT",
                    "HOCVIEN",
                    "SQL Server",
                    "valid summary with matching DIEMTB, XEPLOAI, and GHICHU",
                    "ERROR",
                    _safe_error(error),
                    matches=False
                )


def _check_auth_and_roles(
        client: ApiClient,
        results: list[Result],
        admin_token: str
) -> tuple[str | None, str | None]:
    test_username = "it_gv_" + secrets.token_hex(6)
    test_password = secrets.token_urlsafe(24)
    teacher_token: str | None = None
    register_case = EndpointCase(
        "register_auth_register_post", "POST", "/auth/register", 201
    )
    registered = False
    try:
        status, _ = client.request(
            "POST",
            "/auth/register",
            form={
                "TENDANGNHAP": test_username,
                "MATKHAU": test_password
            }
        )
        _add_result(
            results, register_case.operation_id, register_case.method,
            register_case.path, "public", 201, status,
            "Generated GiaoVu account; password remains in memory."
        )
        registered = status == 201
    except RuntimeError as error:
        _add_result(
            results, register_case.operation_id, register_case.method,
            register_case.path, "public", 201, "ERROR", _safe_error(error),
            matches=False
        )

    if not registered:
        return None, None

    duplicate_case = EndpointCase(
        "register_auth_register_post", "POST", "/auth/register", 409
    )
    try:
        duplicate_status, _ = client.request(
            "POST",
            "/auth/register",
            form={
                "TENDANGNHAP": test_username,
                "MATKHAU": secrets.token_urlsafe(16)
            }
        )
        _add_result(
            results, duplicate_case.operation_id, duplicate_case.method,
            duplicate_case.path, "public", 409, duplicate_status,
            "Duplicate username maps to HTTP 409."
        )
    except RuntimeError as error:
        _add_result(
            results, duplicate_case.operation_id, duplicate_case.method,
            duplicate_case.path, "public", 409, "ERROR", _safe_error(error),
            matches=False
        )

    inactive_login = EndpointCase(
        "login_auth_login_post", "POST", "/auth/login", 400
    )
    try:
        inactive_status, _ = client.request(
            "POST",
            "/auth/login",
            form={
                "TENDANGNHAP": test_username,
                "MATKHAU": test_password
            }
        )
        _add_result(
            results, inactive_login.operation_id, inactive_login.method,
            inactive_login.path, "GiaoVu chưa kích hoạt", 400, inactive_status,
            "Inactive account must not log in."
        )
    except RuntimeError as error:
        _add_result(
            results, inactive_login.operation_id, inactive_login.method,
            inactive_login.path, "GiaoVu chưa kích hoạt", 400, "ERROR",
            _safe_error(error), matches=False
        )

    activate_case = EndpointCase(
        "activate_account_endpoint_accounts__username__activate_patch",
        "PATCH",
        f"/accounts/{test_username}/activate",
        200
    )
    activate_status, _ = _call(
        client, results, activate_case, role="Admin", token=admin_token
    )
    if activate_status == 200:
        try:
            teacher_status, token_body = client.request(
                "POST",
                "/auth/login",
                form={
                    "TENDANGNHAP": test_username,
                    "MATKHAU": test_password
                }
            )
            _add_result(
                results, "login_auth_login_post", "POST", "/auth/login",
                "GiaoVu", 200, teacher_status,
                "Login after Admin activation."
            )
            if teacher_status == 200 and isinstance(token_body, dict):
                teacher_token = token_body.get("access_token")
        except RuntimeError as error:
            _add_result(
                results, "login_auth_login_post", "POST", "/auth/login",
                "GiaoVu", 200, "ERROR", _safe_error(error), matches=False
            )
    else:
        _add_result(
            results, "login_auth_login_post", "POST", "/auth/login",
            "GiaoVu", 200, "CHƯA GỌI",
            "GiaoVu activation failed; role-protected tests continue as Admin.",
            matches=False
        )

    return test_username, teacher_token


def _check_coverage(spec: dict[str, Any], results: list[Result]) -> None:
    seen = {(row.operation_id, row.role) for row in results}
    for path, operations in spec.get("paths", {}).items():
        for method, operation in operations.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            operation_id = operation.get("operationId", f"{method} {path}")
            roles = (
                ("public",)
                if operation_id == "register_auth_register_post"
                else ("Admin", "GiaoVu")
            )
            for role in roles:
                if (operation_id, role) not in seen:
                    _add_result(
                        results, operation_id, method.upper(), path, role,
                        "endpoint called", "CHƯA GỌI",
                        "No call recorded for this route and role.",
                        matches=False
                    )


def _write_report(
        results: list[Result],
        database: str | None,
        error: str | None = None
) -> None:
    counts = {
        state: sum(row.state == state for row in results)
        for state in ("PASS", "FAIL", "CHƯA GỌI")
    }
    lines = [
        "LIVE API INTEGRATION TEST REPORT",
        f"Thời điểm: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"API: {BASE_URL}",
        f"Database đã xác minh: {database or 'CHƯA XÁC MINH'}",
        "Mật khẩu/token: không ghi vào báo cáo hoặc collection.",
        (
            f"Tổng hợp: PASS {counts['PASS']}; FAIL {counts['FAIL']}; "
            f"CHƯA GỌI {counts['CHƯA GỌI']}."
        ),
        "",
        "| Trạng thái | Operation | Phương thức | Endpoint | Vai trò | Mong đợi | Thực tế | Ghi chú |",
        "|---|---|---|---|---|---|---|---|"
    ]
    for row in results:
        lines.append(
            "| {0} | {1} | {2} | {3} | {4} | {5} | {6} | {7} |".format(
                row.state,
                row.operation_id,
                row.method,
                row.path,
                row.role,
                row.expected,
                row.actual,
                row.note.replace("|", "/")
            )
        )
    if error:
        lines.extend(["", "Lỗi/giới hạn:", error])
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_not_run_report(spec: dict[str, Any]) -> None:
    results: list[Result] = []
    _check_coverage(spec, results)
    _write_report(
        results,
        None,
        "Live route matrix has not run in this terminal."
    )


def _test_api(
        client: ApiClient,
        spec: dict[str, Any],
        results: list[Result],
        database_connection: Any,
        database_name: str
) -> None:
    COLLECTION_PATH.write_text(
        json.dumps(
            build_postman_collection(spec),
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    admin_username = input("Admin username: ").strip()
    admin_password = getpass.getpass("Admin password (hidden): ")
    login_case = EndpointCase(
        "login_auth_login_post", "POST", "/auth/login", 200
    )
    try:
        status, body = client.request(
            "POST",
            "/auth/login",
            form={
                "TENDANGNHAP": admin_username,
                "MATKHAU": admin_password
            }
        )
        _add_result(
            results, login_case.operation_id, login_case.method,
            login_case.path, "Admin", 200, status, "Admin login."
        )
    except RuntimeError as error:
        _add_result(
            results, login_case.operation_id, login_case.method,
            login_case.path, "Admin", 200, "ERROR", _safe_error(error),
            matches=False
        )
        return
    finally:
        admin_password = ""

    admin_token = (
        body.get("access_token")
        if status == 200 and isinstance(body, dict)
        else None
    )
    if not admin_token:
        _add_result(
            results, "admin_login_token", "POST", "/auth/login", "Admin",
            "access_token on HTTP 200",
            "missing token" if status == 200 else "login rejected",
            "Protected endpoint groups cannot run without Admin login.",
            matches=False
        )
        return

    _call(
        client,
        results,
        EndpointCase(
            "get_students_students__get", "GET", "/students/", 401,
            {"skip": 0, "limit": 1}
        ),
        role="chưa xác thực",
        token=None,
        expected=401
    )
    try:
        bad_status, _ = client.request(
            "POST",
            "/auth/login",
            form={
                "TENDANGNHAP": "missing_user",
                "MATKHAU": secrets.token_urlsafe(16)
            }
        )
        _add_result(
            results, "login_auth_login_post", "POST", "/auth/login",
            "public", 400, bad_status, "Invalid credentials should map to 400."
        )
    except RuntimeError as error:
        _add_result(
            results, "login_auth_login_post", "POST", "/auth/login",
            "public", 400, "ERROR", _safe_error(error), matches=False
        )

    catalog = _catalog(client, results, admin_token)
    test_username, teacher_token = _check_auth_and_roles(
        client, results, admin_token
    )

    _check_routes(client, results, catalog, admin_token, teacher_token)
    try:
        _test_exam_summary(
            client, results, catalog, admin_token, database_connection
        )
    except FixtureUnavailableError as error:
        _add_result(
            results, "exam_summary_workflow", "TEST", "KETQUATHI/HOCVIEN",
            "SQL Server", "suitable unused exam pair", "CHƯA GỌI",
            str(error), matches=False
        )
    except Exception as error:
        _add_result(
            results, "exam_summary_workflow", "TEST", "KETQUATHI/HOCVIEN",
            "SQL Server", "summary recomputation", "FAIL",
            _safe_error(error), matches=False
        )

    if test_username:
        cleanup_case = EndpointCase(
            "deactivate_account_endpoint_accounts__username__deactivate_patch",
            "PATCH",
            f"/accounts/{test_username}/deactivate",
            200,
            note="Deactivate this run's generated GiaoVu account."
        )
        _call(
            client, results, cleanup_case, role="Admin", token=admin_token
        )
    del admin_token
    if teacher_token:
        del teacher_token
    _ = database_name


def _connect_database() -> tuple[Any, str]:
    """Mở kết nối trực tiếp từ environment/prompt; tuyệt đối không đọc .env."""
    if os.environ.get("DB_NAME") != EXPECTED_DATABASE:
        raise RuntimeError(
            f"Set process variable DB_NAME={EXPECTED_DATABASE} before running."
        )
    if not sys.stdin.isatty():
        raise RuntimeError("Interactive terminal required for hidden prompts.")

    server = os.environ.get("DB_SERVER") or input("SQL Server host: ").strip()
    driver = os.environ.get("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    trusted = os.environ.get("DB_TRUSTED_CONNECTION", "true").lower() in {
        "1", "true", "yes"
    }
    trust_cert = os.environ.get("DB_TRUST_SERVER_CERT", "true").lower() in {
        "1", "true", "yes"
    }
    parts = [
        f"DRIVER={_odbc_value(driver)}",
        f"SERVER={_odbc_value(server)}",
        f"DATABASE={_odbc_value(EXPECTED_DATABASE)}",
        f"TrustServerCertificate={'yes' if trust_cert else 'no'}"
    ]
    if trusted:
        parts.append("Trusted_Connection=yes")
    else:
        username = os.environ.get("DB_USER") or input("SQL Server username: ")
        password = os.environ.get("DB_PASSWORD")
        if password is None:
            password = getpass.getpass("SQL Server password (hidden): ")
        parts.extend([
            f"UID={_odbc_value(username)}",
            f"PWD={_odbc_value(password)}"
        ])

    import pyodbc

    connection = pyodbc.connect(";".join(parts), timeout=10)
    selected = connection.cursor().execute("SELECT DB_NAME()").fetchval()
    if selected != EXPECTED_DATABASE:
        connection.close()
        raise RuntimeError(
            f"SELECT DB_NAME() returned {selected!r}; no writes were made."
        )
    return connection, str(selected)


def _odbc_value(value: str) -> str:
    return "{" + value.replace("}", "}}") + "}"


def _run() -> int:
    client = ApiClient(BASE_URL)
    results: list[Result] = []
    spec: dict[str, Any] | None = None
    database_connection = None
    database_name: str | None = None
    error: str | None = None

    try:
        status, body = client.request("GET", "/openapi.json")
        if status != 200 or not isinstance(body, dict):
            raise RuntimeError(f"OpenAPI returned HTTP {status}.")
        spec = body
        database_connection, database_name = _connect_database()
        _test_api(
            client, spec, results, database_connection, database_name
        )
    except Exception as exception:
        error = _safe_error(exception)
        print(f"Stopped: {type(exception).__name__}: {error}")
    finally:
        if spec is not None:
            _check_coverage(spec, results)
        if database_connection is not None:
            database_connection.close()
        _write_report(results, database_name, error)

    counts = {
        state: sum(row.state == state for row in results)
        for state in ("PASS", "FAIL", "CHƯA GỌI")
    }
    print(
        f"PASS {counts['PASS']}; FAIL {counts['FAIL']}; "
        f"CHƯA GỌI {counts['CHƯA GỌI']}."
    )
    print(f"Report: {REPORT_PATH}")
    print(f"Postman collection: {COLLECTION_PATH}")
    return 0 if counts["FAIL"] == 0 and counts["CHƯA GỌI"] == 0 else 1


def _export_collection() -> int:
    client = ApiClient(BASE_URL)
    try:
        status, spec = client.request("GET", "/openapi.json")
    except RuntimeError as error:
        print(f"Export failed: {_safe_error(error)}")
        return 1
    if status != 200 or not isinstance(spec, dict):
        print(f"OpenAPI returned HTTP {status}.")
        return 1
    collection = build_postman_collection(spec)
    COLLECTION_PATH.write_text(
        json.dumps(collection, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )
    print(f"Exported {len(collection['item'])} requests without credentials.")
    return 0


def _report_not_run() -> int:
    client = ApiClient(BASE_URL)
    try:
        status, spec = client.request("GET", "/openapi.json")
    except RuntimeError as error:
        print(f"OpenAPI request failed: {_safe_error(error)}")
        return 1
    if status != 200 or not isinstance(spec, dict):
        print(f"OpenAPI returned HTTP {status}.")
        return 1
    results: list[Result] = []
    _check_coverage(spec, results)
    _write_report(results, None, "Route tests have not run.")
    print(f"Marked {len(results)} route/role checks CHƯA GỌI.")
    return 0


def main() -> int:
    if "--export-collection" in sys.argv:
        return _export_collection()
    if "--report-not-run" in sys.argv:
        return _report_not_run()
    return _run()


if __name__ == "__main__":
    raise SystemExit(main())
