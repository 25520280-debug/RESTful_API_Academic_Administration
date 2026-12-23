from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.database import get_db
from app.routers.auth_routers import router
from app.schemas.accounts_schema import AccountCreate, AccountLogin


@pytest.fixture
def auth_client():
    test_app = FastAPI()
    test_app.include_router(router, prefix="/auth")
    test_app.dependency_overrides[get_db] = lambda: None

    with TestClient(test_app) as client:
        yield client


def test_register_builds_account_from_json_fields(auth_client):
    with patch("app.routers.auth_routers.register_account") as register_account:
        response = auth_client.post(
            "/auth/register",
            data={"TENDANGNHAP": "user1", "MATKHAU": "password123"}
        )

    assert response.status_code == 201
    assert register_account.call_args.args == (
        None,
        AccountCreate(TENDANGNHAP="user1", MATKHAU="password123")
    )


def test_login_builds_account_from_json_fields(auth_client):
    token_response = {"access_token": "token", "token_type": "bearer"}
    with patch(
        "app.routers.auth_routers.login_account",
        return_value=token_response
    ) as login_account:
        response = auth_client.post(
            "/auth/login",
            data={"TENDANGNHAP": "user1", "MATKHAU": "password123"}
        )

    assert response.status_code == 200
    assert response.json() == token_response
    assert login_account.call_args.args == (
        None,
        AccountLogin(TENDANGNHAP="user1", MATKHAU="password123")
    )
