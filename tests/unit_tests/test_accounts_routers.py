from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.dependencies import AuthenticatedAccount, get_current_account, get_db
from app.core.exceptions import ResourceConflictError
from app.core.roles import AdminRole, GiaoVuRole
from app.models.accounts import TaiKhoan
from app.routers import accounts_routers


@pytest.fixture
def account_client(monkeypatch):
    app = FastAPI()
    app.include_router(accounts_routers.router, prefix="/accounts")
    app.dependency_overrides[get_db] = lambda: None
    account = TaiKhoan(
        TENDANGNHAP="operator",
        MATKHAU="hash-only",
        VAITRO="GiaoVu",
        TRANGTHAI=True
    )
    principal = AuthenticatedAccount(account=account, role=GiaoVuRole())
    app.dependency_overrides[get_current_account] = lambda: principal

    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/accounts/"),
        ("patch", "/accounts/user1/activate"),
        ("patch", "/accounts/user1/deactivate")
    ]
)
def test_giaovu_cannot_manage_accounts(account_client, monkeypatch, method, path):
    service_methods = (
        accounts_routers.get_all_accounts,
        accounts_routers.activate_account,
        accounts_routers.deactivate_account
    )
    for service_method in service_methods:
        monkeypatch.setattr(accounts_routers, service_method.__name__, Mock())

    response = getattr(account_client, method)(path)

    assert response.status_code == 403
    for service_method in service_methods:
        getattr(accounts_routers, service_method.__name__).assert_not_called()


def test_admin_can_list_accounts_without_password_field(account_client, monkeypatch):
    admin_account = TaiKhoan(
        TENDANGNHAP="admin",
        MATKHAU="private-hash",
        VAITRO="Admin",
        TRANGTHAI=True
    )
    account_client.app.dependency_overrides[get_current_account] = lambda: (
        AuthenticatedAccount(account=admin_account, role=AdminRole())
    )
    monkeypatch.setattr(
        accounts_routers,
        "get_all_accounts",
        lambda db, skip, limit: {
            "total": 1,
            "skip": skip,
            "limit": limit,
            "accounts": [
                {
                    "TENDANGNHAP": "user1",
                    "VAITRO": "GiaoVu",
                    "TRANGTHAI": False
                }
            ]
        }
    )

    response = account_client.get("/accounts/")

    assert response.status_code == 200
    assert response.json()["accounts"] == [
        {
            "TENDANGNHAP": "user1",
            "VAITRO": "GiaoVu",
            "TRANGTHAI": False
        }
    ]
    assert "MATKHAU" not in response.json()["accounts"][0]


def test_last_active_admin_deactivation_returns_409(account_client, monkeypatch):
    admin_account = TaiKhoan(
        TENDANGNHAP="admin",
        MATKHAU="private-hash",
        VAITRO="Admin",
        TRANGTHAI=True
    )
    account_client.app.dependency_overrides[get_current_account] = lambda: (
        AuthenticatedAccount(account=admin_account, role=AdminRole())
    )
    deactivate = Mock(
        side_effect=ResourceConflictError(
            "Cannot deactivate the last active Admin account !"
        )
    )
    monkeypatch.setattr(accounts_routers, "deactivate_account", deactivate)

    response = account_client.patch("/accounts/admin/deactivate")

    assert response.status_code == 409
    deactivate.assert_called_once()
