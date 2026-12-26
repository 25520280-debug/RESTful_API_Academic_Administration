from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.general_schemas import PaginatedResponse


class TeacherCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của giáo viên. """

	MAGV		:	str				=	Field(min_length=4, max_length=4)
	HOTEN		:	str				=	Field(min_length=1, max_length=40)
	HOCVI		:	str | None		=	Field(default=None, max_length=10)
	HOCHAM		:	str | None		=	Field(default=None, max_length=10)
	GIOITINH	:	str | None		=	Field(default=None, max_length=3)
	NGSINH		:	date | None		=	None
	NGVL		:	date | None		=	None
	HESO		:	Decimal | None	=	None
	MUCLUONG	:	Decimal | None	=	Field(
		default=None,
		ge=0,
		decimal_places=0,
		description="Lương theo đồng Việt Nam (VND), số nguyên."
	)
	MAKHOA		:	str | None		=	Field(default=None, max_length=4)


class TeacherResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của giáo viên. """

	MAGV		:	str
	HOTEN		:	str
	HOCVI		:	str | None
	HOCHAM		:	str | None
	GIOITINH	:	str | None
	NGSINH		:	date | None
	NGVL		:	date | None
	HESO		:	Decimal | None
	MUCLUONG	:	Decimal | None	=	Field(
		description="Lương theo đồng Việt Nam (VND), số nguyên."
	)
	MAKHOA		:	str | None


class TeacherListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách giáo viên. """

	teachers:	list[TeacherResponse]
