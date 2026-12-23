from fastapi import APIRouter, Depends, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.general_routers import http_exception_for_error

from app.core.exceptions import (
    InvalidInputError,
    DuplicateResourceError
)

from app.services.accounts_services import (
    register_account,
    login_account
)

from app.schemas.accounts_schema import (
    AccountCreate,
    AccountLogin,
    AccountTokenResponse
)

from app.schemas.general_schemas import MessageResponse

router = APIRouter()

@router.post("/register", response_model=MessageResponse, status_code=201)
def register(
        tendangnhap: str = Form(
            ...,
            alias="TENDANGNHAP",
            min_length=4,
            max_length=50
        ),
        matkhau: str = Form(..., alias="MATKHAU", min_length=8),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint đăng ký tài khoản. """

    account = AccountCreate(TENDANGNHAP=tendangnhap, MATKHAU=matkhau)
    try:
        register_account(db, account)

    except DuplicateResourceError as e:
        raise http_exception_for_error(e)

    except InvalidInputError as e:
        raise http_exception_for_error(e)

    return {
        "message": "Account registered successfully !"
    }


@router.post("/login", response_model=AccountTokenResponse)
def login(
        tendangnhap: str = Form(
            ...,
            alias="TENDANGNHAP",
            min_length=4,
            max_length=50
        ),
        matkhau: str = Form(..., alias="MATKHAU", min_length=1),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint đăng nhập và cấp JWT Access Token. """

    account = AccountLogin(TENDANGNHAP=tendangnhap, MATKHAU=matkhau)
    try:
        return login_account(db, account)

    except InvalidInputError as e:
        raise http_exception_for_error(e)