from pydantic import BaseModel, ConfigDict, Field

from app.schemas.general_schemas import PaginatedResponse


class ClassCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của Class. """

	model_config = ConfigDict(extra="forbid")

	MALOP	:	str			=	Field(min_length=3, max_length=3)
	TENLOP	:	str			=	Field(min_length=1, max_length=40)
	TRGLOP	:	str | None	=	Field(default=None, max_length=5)
	MAGVCN	:	str | None	=	Field(default=None, max_length=4)

class ClassResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của Class. """

	MALOP	:	str
	TENLOP	:	str
	TRGLOP	:	str | None
	SISO	:	int
	MAGVCN	:	str | None

class ClassListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của một danh sách Class. """

	classes	:	list[ClassResponse]
