from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from sqlalchemy.orm import Session
import jwt

from app.database import get_db
from app.core.security import decode_access_token
from app.core.exceptions import InvalidRoleError
from app.core.roles import BaseRole, Permission
from app.repositories.accounts_repositories import (
    get_account_by_username
)
from app.models.accounts import TaiKhoan

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedAccount:
    account: TaiKhoan
    role: BaseRole


def get_current_account(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        db: Session = Depends(get_db)
) -> AuthenticatedAccount:
    """ Hàm xác định tài khoản đang đăng nhập. """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        payload = decode_access_token(token)
        username = payload.get("sub")

        if not isinstance(username, str) or not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"}
            )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )

    account = get_account_by_username(db, username)

    if account is None or not account.is_active():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        role = account.get_role()
    except InvalidRoleError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"}
        ) from error

    return AuthenticatedAccount(account=account, role=role)


def require_permission(permission: Permission):
    """ Tạo dependency kiểm tra quyền của vai trò hiện tại. """

    def permission_checker(
            principal: AuthenticatedAccount = Depends(get_current_account)
    ) -> AuthenticatedAccount:
        if not principal.role.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied !"
            )

        return principal

    return permission_checker


require_business_read = require_permission(Permission.READ_BUSINESS_DATA)
require_business_create = require_permission(Permission.CREATE_BUSINESS_DATA)
require_business_update = require_permission(Permission.UPDATE_BUSINESS_DATA)
require_business_delete = require_permission(Permission.DELETE_BUSINESS_DATA)
require_statistics_view = require_permission(Permission.VIEW_STATISTICS)