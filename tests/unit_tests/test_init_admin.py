from unittest.mock import MagicMock, Mock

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


def test_main_creates_account_table_before_prompting_for_admin(monkeypatch):
    events = []
    db = Mock()
    session = MagicMock()
    session.__enter__.return_value = db
    session.__exit__.return_value = False
    monkeypatch.setattr(
        init_admin.Base.metadata,
        "create_all",
        lambda bind: events.append(("create_all", bind))
    )
    monkeypatch.setattr(init_admin, "engine", object())
    monkeypatch.setattr(init_admin, "SessionLocal", Mock(return_value=session))
    monkeypatch.setattr("builtins.input", lambda prompt: "admin1")
    monkeypatch.setattr(init_admin, "getpass", lambda prompt: "safe-password")
    monkeypatch.setattr(init_admin, "admin_account_exists", lambda db: False)
    monkeypatch.setattr(init_admin, "hash_password", lambda password: "hashed")
    monkeypatch.setattr(init_admin, "create_account", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        db,
        "commit",
        Mock(side_effect=lambda: events.append(("commit", None)))
    )

    result = init_admin.main()

    assert result == 0
    assert events[0][0] == "create_all"
    assert events[1][0] == "commit"
