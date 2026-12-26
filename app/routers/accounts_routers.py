from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_permission
from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.core.roles import Permission
from app.database import get_db
from app.routers.general_routers import http_exception_for_error
from app.schemas.accounts_schema import AccountListResponse
from app.schemas.general_schemas import MessageResponse
from app.services.accounts_services import (
    activate_account,
    deactivate_account,
    get_all_accounts,
    remove_account
)

router = APIRouter()
manage_accounts = Depends(require_permission(Permission.MANAGE_ACCOUNTS))


@router.get(
    "/",
    response_model=AccountListResponse,
    dependencies=[manage_accounts]
)
def get_accounts_endpoint(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100)
):
    """Endpoint liệt kê tài khoản, chỉ dành cho Admin."""
    return get_all_accounts(db, skip, limit)


@router.patch(
    "/{username}/activate",
    response_model=MessageResponse,
    dependencies=[manage_accounts]
)
def activate_account_endpoint(
        username: str,
        db: Session = Depends(get_db)
):
    """Endpoint kích hoạt tài khoản, chỉ dành cho Admin."""
    try:
        activate_account(db, username)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Account activated successfully !"}


@router.patch(
    "/{username}/deactivate",
    response_model=MessageResponse,
    dependencies=[manage_accounts]
)
def deactivate_account_endpoint(
        username: str,
        db: Session = Depends(get_db)
):
    """Endpoint vô hiệu hóa tài khoản, chỉ dành cho Admin."""
    try:
        deactivate_account(db, username)
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Account deactivated successfully !"}


@router.delete(
    "/{username}",
    response_model=MessageResponse,
    dependencies=[manage_accounts]
)
def delete_account_endpoint(
        username: str,
        db: Session = Depends(get_db)
):
    try:
        remove_account(db, username)
    except (ResourceConflictError, ResourceNotFoundError) as error:
        raise http_exception_for_error(error) from error
    return {"message": "Account deleted successfully !"}
