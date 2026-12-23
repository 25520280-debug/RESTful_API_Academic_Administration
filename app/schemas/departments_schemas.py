from datetime import date

from pydantic import BaseModel, Field

from app.schemas.general_schemas import PaginatedResponse


class DepartmentCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của khoa. """

	MAKHOA	:	str			=	Field(min_length=1, max_length=4)
	TENKHOA	:	str			=	Field(min_length=1, max_length=40)
	NGTLAP	:	date | None	=	None
	TRGKHOA	:	str | None	=	Field(default=None, max_length=4)


class DepartmentResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của khoa. """

	MAKHOA	:	str
	TENKHOA	:	str
	NGTLAP	:	date | None
	TRGKHOA	:	str | None


class DepartmentListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách khoa. """

	departments	:	list[DepartmentResponse]
