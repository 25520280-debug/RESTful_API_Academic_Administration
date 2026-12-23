from unittest.mock import Mock

import pytest

import init_admin


def test_initialize_admin_creates_active_admin_and_commits(monkeypatch):
    exists = Mock(return_value=False)
    create = Mock()
    hashed_password = Mock(return_value="hashed-value")
    monkeypatch.setattr(init_admin, "admin_account_exists", exists)
    monkeypatch.setattr(init_admin, "create_account", create)
    monkeypatch.setattr(init_admin, "hash_password", hashed_password)
    db = Mock()

    init_admin.initialize_admin(db, "admin1", "safe-password")

    exists.assert_called_once_with(db)
    hashed_password.assert_called_once_with("safe-password")
    create.assert_called_once_with(
        db,
        "admin1",
        "hashed-value",
        "Admin",
        is_active=True
    )
    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_initialize_admin_refuses_second_admin_without_writing(monkeypatch):
    monkeypatch.setattr(
        init_admin,
        "admin_account_exists",
        Mock(return_value=True)
    )
    create = Mock()
    monkeypatch.setattr(init_admin, "create_account", create)
    db = Mock()

    with pytest.raises(RuntimeError, match="already exists"):
        init_admin.initialize_admin(db, "admin2", "safe-password")

    create.assert_not_called()
    db.commit.assert_not_called()
