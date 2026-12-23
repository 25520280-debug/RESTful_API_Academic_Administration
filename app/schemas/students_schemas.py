from datetime import date

from pydantic import BaseModel

from app.schemas.general_schemas import PaginatedResponse


class StudentCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của học viên. """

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


class StudentListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách học viên. """

	students	:	list[StudentResponse]
