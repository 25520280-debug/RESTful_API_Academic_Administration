from pydantic import BaseModel


class MessageResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của thông báo. """

	message	:	str


class PaginatedResponse(BaseModel):
	""" Cấu trúc dữ liệu phân trang dùng chung. """

	total	:	int
	skip	:	int
	limit	:	int
