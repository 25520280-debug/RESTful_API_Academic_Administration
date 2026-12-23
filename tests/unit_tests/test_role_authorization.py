import base64
import json
import jwt
import pytest
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import Mock

from app.core.dependencies import get_db
from app.config import settings
from app.core.security import create_access_token, decode_access_token
from app.core.roles import (
    AdminRole,
    GiaoVuRole,
    Permission,
    create_role
)
from app.models.accounts import TaiKhoan
from app.routers import (
    auth_routers,
    classes_routers,
    departments_routers,
    exam_results_routers,
    prerequisites_routers,
    statistics_routers,
    students_routers,
    subjects_routers,
    teachers_routers,
    teaching_assignments_routers
)


@pytest.fixture
def client():
    app = FastAPI()
    routers = (
        (auth_routers, "/auth"),
        (classes_routers, "/classes"),
        (departments_routers, "/departments"),
        (exam_results_routers, "/exam-results"),
        (prerequisites_routers, "/prerequisites"),
        (statistics_routers, "/statistics"),
        (students_routers, "/students"),
        (subjects_routers, "/subjects"),
        (teachers_routers, "/teachers"),
        (teaching_assignments_routers, "/teaching-assignments")
    )
    for router_module, prefix in routers:
        app.include_router(router_module.router, prefix=prefix)
    app.dependency_overrides[get_db] = lambda: None

    with TestClient(app) as test_client:
        yield test_client


def _set_account(monkeypatch, role="GiaoVu", active=True):
    account = TaiKhoan(
        TENDANGNHAP="user1",
        MATKHAU="hashed",
        VAITRO=role,
        TRANGTHAI=active
    )
    monkeypatch.setattr(
        "app.core.dependencies.decode_access_token",
        lambda token: {"sub": "user1"}
    )
    monkeypatch.setattr(
        "app.core.dependencies.get_account_by_username",
        lambda db, username: account
    )
    return account


def test_roles_implement_permission_policy():
    admin = AdminRole()
    teaching_staff = GiaoVuRole()

    assert all(admin.has_permission(permission) for permission in Permission)
    assert teaching_staff.has_permission(Permission.READ_BUSINESS_DATA)
    assert teaching_staff.has_permission(Permission.CREATE_BUSINESS_DATA)
    assert teaching_staff.has_permission(Permission.UPDATE_BUSINESS_DATA)
    assert teaching_staff.has_permission(Permission.VIEW_STATISTICS)
    assert not teaching_staff.has_permission(Permission.DELETE_BUSINESS_DATA)
    assert not teaching_staff.has_permission(Permission.MANAGE_ACCOUNTS)
    assert isinstance(create_role("Admin"), AdminRole)
    assert isinstance(create_role("GiaoVu"), GiaoVuRole)


def test_protected_route_returns_401_without_or_invalid_bearer(client, monkeypatch):
    missing = client.get("/students/")
    wrong_scheme = client.get(
        "/students/",
        headers={"Authorization": "Basic dXNlcjpwYXNz"}
    )
    monkeypatch.setattr(
        "app.core.dependencies.decode_access_token",
        lambda token: (_ for _ in ()).throw(jwt.InvalidTokenError("invalid"))
    )
    invalid_token = client.get(
        "/students/",
        headers={"Authorization": "Bearer invalid"}
    )

    assert missing.status_code == 401
    assert wrong_scheme.status_code == 401
    assert invalid_token.status_code == 401


def test_tampered_expired_and_malformed_tokens_return_401(client, monkeypatch):
    _set_account(monkeypatch, role="Admin")
    test_secret = "unit-test-secret-key-that-is-at-least-32-bytes-long"
    monkeypatch.setattr(settings, "secret_key", test_secret)
    monkeypatch.setattr(
        "app.core.dependencies.decode_access_token",
        decode_access_token
    )
    monkeypatch.setattr(
        "app.routers.students_routers.get_all_students",
        lambda db, skip, limit: {
            "total": 0,
            "skip": skip,
            "limit": limit,
            "students": []
        }
    )
    valid_token = create_access_token("user1", "Admin")
    header, encoded_payload, signature = valid_token.split(".")
    payload_bytes = base64.urlsafe_b64decode(
        encoded_payload + "=" * (-len(encoded_payload) % 4)
    )
    payload = json.loads(payload_bytes)
    payload["sub"] = "tampered"
    tampered_payload = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).rstrip(b"=").decode()
    tampered_token = f"{header}.{tampered_payload}.{signature}"
    expired_token = jwt.encode(
        {
            "sub": "user1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1)
        },
        settings.secret_key,
        algorithm="HS256"
    )
    wrong_signature_token = jwt.encode(
        {
            "sub": "user1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=1)
        },
        "different-unit-test-secret-that-is-also-long-enough",
        algorithm="HS256"
    )

    for token in ("malformed", tampered_token, expired_token, wrong_signature_token):
        response = client.get(
            "/students/",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401


@pytest.mark.parametrize(
    ("role", "active", "account_exists", "expected_status"),
    [
        ("GiaoVu", False, True, 401),
        ("UnknownRole", True, True, 401),
        ("GiaoVu", True, False, 401),
        ("GiaoVu", True, True, 200)
    ]
)
def test_current_database_account_state_controls_authentication(
        client,
        monkeypatch,
        role,
        active,
        account_exists,
        expected_status
):
    _set_account(monkeypatch, role=role, active=active)
    if not account_exists:
        monkeypatch.setattr(
            "app.core.dependencies.get_account_by_username",
            lambda db, username: None
        )
    monkeypatch.setattr(
        "app.routers.students_routers.get_all_students",
        lambda db, skip, limit: {
            "total": 0,
            "skip": skip,
            "limit": limit,
            "students": []
        }
    )

    response = client.get(
        "/students/",
        headers={"Authorization": "Bearer valid"}
    )

    assert response.status_code == expected_status


def test_giaovu_can_read_but_cannot_delete(client, monkeypatch):
    _set_account(monkeypatch, role="GiaoVu")
    monkeypatch.setattr(
        "app.routers.students_routers.get_all_students",
        lambda db, skip, limit: {
            "total": 0,
            "skip": skip,
            "limit": limit,
            "students": []
        }
    )
    delete_student = Mock()
    monkeypatch.setattr(
        "app.routers.students_routers.delete_student",
        delete_student
    )
    headers = {"Authorization": "Bearer valid"}

    read_response = client.get("/students/", headers=headers)
    delete_response = client.delete("/students/HV001", headers=headers)

    assert read_response.status_code == 200
    assert delete_response.status_code == 403
    delete_student.assert_not_called()


def test_giaovu_can_create_and_update_business_data(client, monkeypatch):
    _set_account(monkeypatch, role="GiaoVu")
    create_student = Mock()
    update_student = Mock(return_value=None)
    monkeypatch.setattr(
        "app.routers.students_routers.create_student",
        create_student
    )
    monkeypatch.setattr(
        "app.routers.students_routers.update_student",
        update_student
    )
    params = {
        "mahv": "HV001",
        "ho": "Nguyen",
        "ten": "An",
        "ngsinh": "2000-01-01",
        "gioitinh": "Nam",
        "malop": "L01"
    }
    headers = {"Authorization": "Bearer valid"}

    created = client.post("/students/", params=params, headers=headers)
    updated = client.put("/students/", params=params, headers=headers)

    assert created.status_code == 201
    assert updated.status_code == 200
    create_student.assert_called_once()
    update_student.assert_called_once()


def test_giaovu_can_view_statistics(client, monkeypatch):
    _set_account(monkeypatch, role="GiaoVu")
    monkeypatch.setattr(
        "app.routers.statistics_routers.get_overview",
        lambda db: {
            "students": 1,
            "classes": 1,
            "teachers": 1,
            "subjects": 1
        }
    )

    response = client.get(
        "/statistics/overview",
        headers={"Authorization": "Bearer valid"}
    )

    assert response.status_code == 200
    assert response.json()["students"] == 1


def test_admin_can_delete_and_database_role_change_applies(client, monkeypatch):
    account = _set_account(monkeypatch, role="GiaoVu")
    delete_student = Mock()
    monkeypatch.setattr(
        "app.routers.students_routers.delete_student",
        delete_student
    )
    headers = {"Authorization": "Bearer valid"}

    denied = client.delete("/students/HV001", headers=headers)
    account.VAITRO = "Admin"
    allowed = client.delete("/students/HV001", headers=headers)

    assert denied.status_code == 403
    assert allowed.status_code == 200
    delete_student.assert_called_once()


def test_business_and_statistics_routes_require_permissions():
    route_modules = (
        classes_routers,
        departments_routers,
        exam_results_routers,
        prerequisites_routers,
        statistics_routers,
        students_routers,
        subjects_routers,
        teachers_routers,
        teaching_assignments_routers
    )

    for router_module in route_modules:
        for route in router_module.router.routes:
            assert route.dependencies, f"{route.path} has no permission dependency"

    for route in auth_routers.router.routes:
        assert not route.dependencies
