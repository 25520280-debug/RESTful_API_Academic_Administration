from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)


@dataclass(frozen=True)
class ExamAttempt:
    """Thông tin tối thiểu của một lần thi đã lưu."""

    attempt: int
    exam_date: date | None
    score: Decimal | None


@dataclass(frozen=True)
class ExamResultRuleContext:
    """Dữ liệu cần thiết để kiểm tra các quy tắc kết quả thi."""

    operation: Literal["create", "update", "delete"]
    student_id: str
    subject_id: str
    attempt: int
    exam_date: date | None
    score: Decimal | None
    existing_attempts: tuple[ExamAttempt, ...]
    subject_completed: bool


class AbcQuyTacThi(ABC):
    """Lớp cơ sở trừu tượng cho các quy tắc kết quả thi."""

    @abstractmethod
    def validate(self, context: ExamResultRuleContext) -> None:
        """Kiểm tra dữ liệu theo một quy tắc thi."""


class QuyTacDiemThi(AbcQuyTacThi):
    """Kiểm tra điểm thi nằm trong khoảng 0 đến 10, tối đa hai số lẻ."""

    def validate(self, context: ExamResultRuleContext) -> None:
        if context.operation == "delete":
            return
        score = context.score
        if (
            score is None
            or score < Decimal("0")
            or score > Decimal("10")
            or score.as_tuple().exponent < -2
        ):
            raise InvalidInputError("Exam score must be between 0 and 10 with at most 2 decimal places !")


class QuyTacSoLanThiLienTiep(AbcQuyTacThi):
    """Giới hạn ba lần thi và yêu cầu số lần thi liên tiếp."""

    def validate(self, context: ExamResultRuleContext) -> None:
        if context.operation != "create":
            return

        if not 1 <= context.attempt <= 3:
            raise InvalidInputError("Exam attempt must be between 1 and 3 !")
        existing_numbers = sorted(
            attempt.attempt for attempt in context.existing_attempts
        )
        if context.attempt in existing_numbers:
            raise DuplicateResourceError("Exam attempt already exists !")
        if (
            existing_numbers != list(range(1, len(existing_numbers) + 1))
            or context.attempt != len(existing_numbers) + 1
        ):
            raise InvalidInputError("Exam attempts must be consecutive, starting from 1 !")


class QuyTacDaHocXongMon(AbcQuyTacThi):
    """Yêu cầu lớp của học viên đã kết thúc môn trước ngày thi."""

    def validate(self, context: ExamResultRuleContext) -> None:
        if (
            context.operation != "delete"
            and not context.subject_completed
        ):
            raise InvalidInputError("The student's class must complete the subject before the exam !")


class QuyTacThiLaiDuoiNam(AbcQuyTacThi):
    """Chỉ cho phép thi lại khi lần thi trước dưới 5 điểm."""

    def validate(self, context: ExamResultRuleContext) -> None:
        if context.operation == "delete" or context.attempt <= 1:
            return

        previous = self._previous_attempt(context)
        if previous is None or previous.score is None or previous.score >= Decimal("5"):
            raise InvalidInputError("The previous exam score must be below 5 to retake the subject !")

    @staticmethod
    def _previous_attempt(context: ExamResultRuleContext) -> ExamAttempt | None:
        return next(
            (
                attempt
                for attempt in context.existing_attempts
                if attempt.attempt == context.attempt - 1
            ),
            None
        )


class QuyTacNgayThiSauLanTruoc(AbcQuyTacThi):
    """Yêu cầu ngày thi sau lớn hơn ngày thi lần trước."""

    def validate(self, context: ExamResultRuleContext) -> None:
        if context.operation == "delete" or context.attempt <= 1:
            return

        previous = QuyTacThiLaiDuoiNam._previous_attempt(context)
        if (
            previous is None
            or previous.exam_date is None
            or context.exam_date is None
            or context.exam_date <= previous.exam_date
        ):
            raise InvalidInputError("The exam date must be later than the previous attempt !")


class QuyTacChiSuaXoaLanThiCuoi(AbcQuyTacThi):
    """Chỉ cho phép cập nhật hoặc xóa lần thi cuối cùng."""

    def validate(self, context: ExamResultRuleContext) -> None:
        if context.operation == "create":
            return

        existing_numbers = [
            attempt.attempt for attempt in context.existing_attempts
        ]
        if context.attempt not in existing_numbers:
            raise ResourceNotFoundError("Exam result not found !")
        if context.attempt != max(existing_numbers):
            raise ResourceConflictError("Only the latest exam attempt can be updated or deleted !")


EXAM_RESULT_RULES: tuple[AbcQuyTacThi, ...] = (
    QuyTacDiemThi(),
    QuyTacSoLanThiLienTiep(),
    QuyTacDaHocXongMon(),
    QuyTacThiLaiDuoiNam(),
    QuyTacNgayThiSauLanTruoc(),
    QuyTacChiSuaXoaLanThiCuoi()
)
