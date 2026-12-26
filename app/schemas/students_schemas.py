from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.general_schemas import PaginatedResponse


class StudentCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của học viên. """

	model_config = ConfigDict(extra="forbid")

	MAHV	:	str
	HO	:	str
	TEN	:	str
	NGSINH	:	date
	GIOITINH	:	str
	MALOP	:	str


class StudentResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của học viên. """

	MAHV	:	str
	HO	:	str
	TEN	:	str
	NGSINH	:	date
	GIOITINH	:	str
	MALOP	:	str
	GHICHU	:	str | None = None
	DIEMTB	:	Decimal | None = None
	XEPLOAI	:	str | None = None


class StudentListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách học viên. """

	students	:	list[StudentResponse]
