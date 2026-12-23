from pydantic import BaseModel, Field

from app.schemas.general_schemas import PaginatedResponse


class PrerequisiteCreate(BaseModel):
	""" Cấu trúc dữ liệu đầu vào của môn học tiên quyết. """

	MAMH		:	str	=	Field(min_length=1, max_length=10)
	MAMH_TRUOC	:	str	=	Field(min_length=1, max_length=10)


class PrerequisiteUpdate(BaseModel):
	""" Cấu trúc dữ liệu cập nhật môn học tiên quyết. """

	OLD_MAMH		:	str	=	Field(min_length=1, max_length=10)
	OLD_MAMH_TRUOC	:	str	=	Field(min_length=1, max_length=10)
	MAMH			:	str	=	Field(min_length=1, max_length=10)
	MAMH_TRUOC		:	str	=	Field(min_length=1, max_length=10)


class PrerequisiteResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của môn học tiên quyết. """

	MAMH		:	str
	MAMH_TRUOC	:	str


class PrerequisiteListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách môn học tiên quyết. """

	prerequisites	:	list[PrerequisiteResponse]
