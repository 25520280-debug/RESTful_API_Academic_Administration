from pydantic import BaseModel, Field

from app.schemas.general_schemas import PaginatedResponse


class AccountCreate(BaseModel):
    """ Cấu trúc dữ liệu đầu vào lúc tạo tài khoản. """

    TENDANGNHAP : str = Field(min_length=4, max_length=50)
    MATKHAU     : str = Field(min_length=8)

class AccountLogin(BaseModel):
    """ Cấu trúc dữ liệu đầu vào lúc đăng nhập tài khoản. """

    TENDANGNHAP :   str = Field(min_length=4, max_length=50)
    MATKHAU     :   str = Field(min_length=1)

class AccountResponse(BaseModel):
    """ Cấu trúc dữ liệu đầu ra khi truy xuất tài khoản. """

    TENDANGNHAP : str
    VAITRO      : str
    TRANGTHAI   : bool


class AccountListResponse(PaginatedResponse):
    """Cấu trúc dữ liệu danh sách tài khoản."""

    accounts: list[AccountResponse]


class AccountTokenResponse(BaseModel):
    """ Cấu trúc dữ liệu đầu ra của một JWT. """

    access_token: str
    token_type: str = "bearer"