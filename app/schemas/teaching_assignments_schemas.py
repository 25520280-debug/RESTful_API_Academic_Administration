from datetime import date
from pydantic import BaseModel, Field

from app.schemas.general_schemas import PaginatedResponse


class TeachingAssignmentCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của phân công giảng dạy. """

	MALOP	:	str	=	Field(min_length=3, max_length=3)
	MAMH	:	str	=	Field(min_length=1, max_length=10)
	MAGV	:	str | None	=	Field(default=None, max_length=4)
	HOCKY	:	int	=	Field(ge=1, le=3)
	NAM		:	int	=	Field(ge=1, le=32767)
	TUNGAY	:	date
	DENNGAY	:	date


class TeachingAssignmentResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của phân công giảng dạy. """

	MALOP	:	str
	MAMH	:	str
	MAGV	:	str | None
	HOCKY	:	int | None
	NAM		:	int | None
	TUNGAY	:	date | None
	DENNGAY	:	date | None


class TeachingAssignmentListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách phân công giảng dạy. """

	teaching_assignments	:	list[TeachingAssignmentResponse]
