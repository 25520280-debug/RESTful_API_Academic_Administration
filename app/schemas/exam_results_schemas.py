from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.general_schemas import PaginatedResponse


class ExamResultCreate(BaseModel):
    """ Cấu trúc dữ liệu đầu vào khi tạo kết quả thi. """

    model_config = ConfigDict(extra="forbid")

    MAHV: str = Field(min_length=1, max_length=5)
    MAMH: str = Field(min_length=1, max_length=10)
    NGTHI: date
    DIEM: Decimal = Field(ge=Decimal("0"), le=Decimal("10"), max_digits=4, decimal_places=2)


class ExamResultUpdate(BaseModel):
    """ Cấu trúc dữ liệu đầu vào khi cập nhật kết quả thi. """

    NGTHI: date
    DIEM: Decimal = Field(ge=Decimal("0"), le=Decimal("10"), max_digits=4, decimal_places=2)


class ExamResultResponse(BaseModel):
	""" Cấu trúc dữ liệu đầu ra của kết quả thi. """

	MAHV	:	str
	MAMH	:	str
	NGTHI	:	date | None
	DIEM	:	Decimal | None
	KQUA	:	str | None


class ExamResultListResponse(PaginatedResponse):
	""" Cấu trúc dữ liệu đầu ra của danh sách kết quả thi. """

	exam_results	:	list[ExamResultResponse]
