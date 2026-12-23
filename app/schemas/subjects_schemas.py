from pydantic import BaseModel, Field

from app.schemas.general_schemas import PaginatedResponse


class SubjectCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của môn học. """

	MAMH	:	str			=	Field(min_length=1, max_length=10)
	TENMH	:	str			=	Field(min_length=1, max_length=40)
	TCLT	:	int | None	=	Field(default=None, ge=0, le=255)
	TCTH	:	int | None	=	Field(default=None, ge=0, le=255)
	MAKHOA	:	str | None	=	Field(default=None, max_length=4)


class SubjectResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của môn học. """

	MAMH	:	str
	TENMH	:	str
	TCLT	:	int | None
	TCTH	:	int | None
	MAKHOA	:	str | None


class SubjectListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách môn học. """

	subjects	:	list[SubjectResponse]
