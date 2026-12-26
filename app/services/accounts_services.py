from sqlalchemy.orm import Session

from app.core.exceptions import (
    InvalidInputError,
    DuplicateResourceError,
    ResourceConflictError,
    ResourceNotFoundError
)

from app.repositories.accounts_repositories import (
    get_account_by_username,
    create_account,
    count_accounts,
    get_accounts,
    update_account_status,
    count_active_admin_accounts,
    delete_account as delete_account_from_repo
)

from app.schemas.accounts_schema import (
    AccountCreate,
    AccountLogin
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.services.general_services import build_paginated_response

def authenticate_account(
        db: Session,
        data: AccountLogin
):
    """ Hàm xác thực thông tin đăng nhập. """

    account = get_account_by_username(db, data.TENDANGNHAP)

    if account is None:
        raise InvalidInputError("Invalid username or password !")

    if not account.is_active():
        raise InvalidInputError("Invalid username or password !")

    if not verify_password(data.MATKHAU, account.MATKHAU):
        raise InvalidInputError("Invalid username or password !")

    return account

def register_account(
        db: Session,
        data: AccountCreate
):
    """ Hàm đăng ký tài khoản mới. """

    if get_account_by_username(db, data.TENDANGNHAP) is not None:
        raise DuplicateResourceError("Account already exists !")

    try:
        hashed_password = hash_password(data.MATKHAU)

    except ValueError:
        raise InvalidInputError("Password exceeds maximum length !")

    try:
        create_account(
            db,
            data.TENDANGNHAP,
            hashed_password,
            "GiaoVu",
            is_active=False
        )

        db.commit()

    except Exception:
        db.rollback()
        raise


def get_all_accounts(
        db: Session,
        skip: int = 0,
        limit: int = 10
) -> dict:
    """Lấy danh sách tài khoản phân trang."""
    return build_paginated_response(
        count_accounts(db),
        skip,
        limit,
        get_accounts(db, skip, limit),
        "accounts"
    )


def _set_account_status(
        db: Session,
        username: str,
        is_active: bool
) -> None:
    """Cập nhật trạng thái tài khoản và commit trong transaction hiện tại."""
    account = get_account_by_username(db, username)
    if account is None:
        raise ResourceNotFoundError("Account not found !")

    if (
        not is_active
        and account.has_role("Admin")
        and account.is_active()
        and count_active_admin_accounts(db) <= 1
    ):
        raise ResourceConflictError("Cannot deactivate the last active Admin account !")

    try:
        affected_rows = update_account_status(db, username, is_active)
        if affected_rows == 0:
            raise ResourceNotFoundError("Account not found !")
        db.commit()
    except Exception:
        db.rollback()
        raise


def activate_account(db: Session, username: str) -> None:
    """Kích hoạt tài khoản."""
    _set_account_status(db, username, True)


def deactivate_account(db: Session, username: str) -> None:
    """Vô hiệu hóa tài khoản."""
    _set_account_status(db, username, False)


def remove_account(db: Session, username: str) -> None:
    account = get_account_by_username(db, username)
    if account is None:
        raise ResourceNotFoundError("Account not found !")
    if (
        account.has_role("Admin")
        and account.is_active()
        and count_active_admin_accounts(db) <= 1
    ):
        raise ResourceConflictError("Cannot delete the last active Admin account !")
    try:
        if delete_account_from_repo(db, username) == 0:
            raise ResourceNotFoundError("Account not found !")
        db.commit()
    except Exception:
        db.rollback()
        raise


def login_account(db: Session, data: AccountLogin):
    account = authenticate_account(db, data)

    token = create_access_token(
        account.TENDANGNHAP,
        account.VAITRO
    )

    return {
        "access_token": token,
        "token_type": "bearer"
    }