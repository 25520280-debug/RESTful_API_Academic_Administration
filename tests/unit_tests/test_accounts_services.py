from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from app.core.exceptions import (
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories import accounts_repositories
from app.schemas.accounts_schema import AccountCreate, AccountLogin
from app.services import accounts_services


def test_registration_schema_rejects_client_supplied_role():
    with pytest.raises(ValidationError):
        AccountCreate(
            TENDANGNHAP="user1",
            MATKHAU="password123",
            VAITRO="Admin"
        )


def test_registration_creates_inactive_giaovu_account(monkeypatch):
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=None)
    )
    monkeypatch.setattr(accounts_services, "hash_password", Mock(return_value="hashed"))
    create = Mock()
    monkeypatch.setattr(accounts_services, "create_account", create)
    db = Mock()

    accounts_services.register_account(
        db,
        AccountCreate(TENDANGNHAP="user1", MATKHAU="password123")
    )

    create.assert_called_once_with(
        db,
        "user1",
        "hashed",
        "GiaoVu",
        is_active=False
    )
    db.commit.assert_called_once()


def test_inactive_account_cannot_authenticate(monkeypatch):
    account = Mock()
    account.is_active.return_value = False
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    verify_password = Mock()
    monkeypatch.setattr(accounts_services, "verify_password", verify_password)

    with pytest.raises(InvalidInputError, match="Invalid username or password"):
        accounts_services.authenticate_account(
            Mock(),
            AccountLogin(TENDANGNHAP="user1", MATKHAU="password123")
        )

    verify_password.assert_not_called()


def test_account_list_query_does_not_select_password():
    db = Mock()
    db.execute.return_value.fetchall.return_value = []

    accounts = accounts_repositories.get_accounts(db, 5, 10)

    statement, params = db.execute.call_args.args
    query = str(statement)
    assert accounts == []
    assert "SELECT TENDANGNHAP, VAITRO, TRANGTHAI" in query
    assert "MATKHAU" not in query
    assert "OFFSET :skip" in query
    assert params == {"skip": 5, "limit": 10}


def test_account_status_write_uses_bound_values():
    db = Mock()
    db.execute.return_value.rowcount = 1

    affected_rows = accounts_repositories.update_account_status(
        db,
        "user1",
        False
    )

    statement, params = db.execute.call_args.args
    assert affected_rows == 1
    assert "TENDANGNHAP = :username" in str(statement)
    assert "TRANGTHAI = :is_active" in str(statement)
    assert params == {"username": "user1", "is_active": False}


def test_account_delete_uses_bound_username():
    db = Mock()
    db.execute.return_value.rowcount = 1

    affected_rows = accounts_repositories.delete_account(db, "user1")

    statement, params = db.execute.call_args.args
    assert affected_rows == 1
    assert "DELETE FROM TAIKHOAN" in str(statement)
    assert params == {"username": "user1"}


def test_active_admin_count_query_uses_bound_role_and_status():
    db = Mock()
    db.execute.return_value.scalar.return_value = 1

    active_count = accounts_repositories.count_active_admin_accounts(db)

    statement, params = db.execute.call_args.args
    assert active_count == 1
    assert "VAITRO = :role" in str(statement)
    assert "TRANGTHAI = :is_active" in str(statement)
    assert params == {"role": "Admin", "is_active": True}


def test_activate_missing_account_raises_not_found_without_commit(monkeypatch):
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=None)
    )
    update = Mock()
    monkeypatch.setattr(accounts_services, "update_account_status", update)
    db = Mock()

    with pytest.raises(ResourceNotFoundError):
        accounts_services.activate_account(db, "missing")

    update.assert_not_called()
    db.commit.assert_not_called()


@pytest.mark.parametrize(
    ("service_method", "active"),
    [
        ("activate_account", True),
        ("deactivate_account", False)
    ]
)
def test_account_status_change_commits(monkeypatch, service_method, active):
    account = Mock()
    account.has_role.return_value = False
    account.is_active.return_value = True
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(accounts_services, "update_account_status", update)
    db = Mock()

    getattr(accounts_services, service_method)(db, "user1")

    update.assert_called_once_with(db, "user1", active)
    db.commit.assert_called_once()


def test_last_active_admin_cannot_be_deactivated(monkeypatch):
    account = Mock()
    account.has_role.return_value = True
    account.is_active.return_value = True
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    count = Mock(return_value=1)
    monkeypatch.setattr(accounts_services, "count_active_admin_accounts", count)
    update = Mock()
    monkeypatch.setattr(accounts_services, "update_account_status", update)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="last active Admin"):
        accounts_services.deactivate_account(db, "admin1")

    count.assert_called_once_with(db)
    update.assert_not_called()
    db.commit.assert_not_called()


def test_admin_can_be_deactivated_when_another_active_admin_exists(monkeypatch):
    account = Mock()
    account.has_role.return_value = True
    account.is_active.return_value = True
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    monkeypatch.setattr(
        accounts_services,
        "count_active_admin_accounts",
        Mock(return_value=2)
    )
    update = Mock(return_value=1)
    monkeypatch.setattr(accounts_services, "update_account_status", update)
    db = Mock()

    accounts_services.deactivate_account(db, "admin1")

    update.assert_called_once_with(db, "admin1", False)
    db.commit.assert_called_once()


def test_last_active_admin_cannot_be_deleted(monkeypatch):
    account = Mock()
    account.has_role.return_value = True
    account.is_active.return_value = True
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    monkeypatch.setattr(
        accounts_services,
        "count_active_admin_accounts",
        Mock(return_value=1)
    )
    delete = Mock()
    monkeypatch.setattr(accounts_services, "delete_account_from_repo", delete)
    db = Mock()

    with pytest.raises(ResourceConflictError, match="last active Admin"):
        accounts_services.remove_account(db, "admin1")

    delete.assert_not_called()
    db.commit.assert_not_called()


def test_admin_can_be_deleted_when_another_active_admin_exists(monkeypatch):
    account = Mock()
    account.has_role.return_value = True
    account.is_active.return_value = True
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    monkeypatch.setattr(
        accounts_services,
        "count_active_admin_accounts",
        Mock(return_value=2)
    )
    delete = Mock(return_value=1)
    monkeypatch.setattr(accounts_services, "delete_account_from_repo", delete)
    db = Mock()

    accounts_services.remove_account(db, "admin1")

    delete.assert_called_once_with(db, "admin1")
    db.commit.assert_called_once()


def test_account_status_write_failure_rolls_back(monkeypatch):
    account = Mock()
    account.has_role.return_value = False
    account.is_active.return_value = True
    monkeypatch.setattr(
        accounts_services,
        "get_account_by_username",
        Mock(return_value=account)
    )
    monkeypatch.setattr(
        accounts_services,
        "update_account_status",
        Mock(side_effect=RuntimeError("write failed"))
    )
    db = Mock()

    with pytest.raises(RuntimeError, match="write failed"):
        accounts_services.deactivate_account(db, "user1")

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
