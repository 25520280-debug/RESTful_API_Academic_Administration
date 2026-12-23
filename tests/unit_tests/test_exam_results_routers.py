from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.dependencies import AuthenticatedAccount, get_current_account, get_db
from app.core.roles import GiaoVuRole
from app.models.accounts import TaiKhoan
from app.routers import exam_results_routers


def test_giaovu_cannot_delete_exam_results(monkeypatch):
    app = FastAPI()
    app.include_router(exam_results_routers.router, prefix="/exam-results")
    account = TaiKhoan(
        TENDANGNHAP="operator",
        MATKHAU="non-secret-test-hash",
        VAITRO="GiaoVu",
        TRANGTHAI=True
    )
    principal = AuthenticatedAccount(account=account, role=GiaoVuRole())
    app.dependency_overrides[get_current_account] = lambda: principal
    app.dependency_overrides[get_db] = lambda: None
    delete = Mock()
    monkeypatch.setattr(exam_results_routers, "delete_exam_result", delete)

    with TestClient(app) as client:
        response = client.delete("/exam-results/HV001/MH001/1")

    app.dependency_overrides.clear()
    assert response.status_code == 403
    delete.assert_not_called()
