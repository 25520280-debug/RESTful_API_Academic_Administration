from datetime import date, datetime
from decimal import Decimal
from typing import Callable, Literal

from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.exam_results_queries import (
    count_exam_results_from_repo,
    create_exam_result_from_repo,
    delete_exam_result_from_repo,
    get_exam_attempts_from_repo,
    get_exam_result_from_repo,
    get_exam_results_from_repo,
    refresh_student_exam_summary_from_repo,
    subject_completed_before_exam_from_repo,
    student_exists_from_repo,
    subject_exists_from_repo,
    update_exam_result_from_repo
)
from app.schemas.exam_results_schemas import ExamResultCreate, ExamResultUpdate
from app.services.exam_results_rules import (
    EXAM_RESULT_RULES,
    ExamAttempt,
    ExamResultRuleContext
)
from app.services.general_services import build_paginated_response


def get_all_exam_results(
        db: Session,
        skip: int = 0,
        limit: int = 10,
        student_id: str | None = None,
        subject_id: str | None = None,
        attempt: int | None = None,
        outcome: str | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> dict:
    """ Hàm kiểm tra danh sách kết quả thi. """
    if min_score is not None and max_score is not None and min_score > max_score:
        raise InvalidInputError("Minimum score cannot exceed maximum score !")
    filters = (student_id, subject_id, attempt, outcome, min_score, max_score)
    return build_paginated_response(
        count_exam_results_from_repo(db, *filters),
        skip,
        limit,
        get_exam_results_from_repo(db, skip, limit, *filters),
        "exam_results"
    )


def get_exam_result_by_id(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int
) -> dict:
    """ Hàm truy xuất kết quả thi. """
    result = get_exam_result_from_repo(db, student_id, subject_id, attempt)
    if result is None:
        raise ResourceNotFoundError("Exam result not found !")
    return result


def _load_rule_context(
        db: Session,
        operation: Literal["create", "update", "delete"],
        student_id: str,
        subject_id: str,
        attempt: int,
        exam_date: date | None,
        score: Decimal | None
) -> ExamResultRuleContext:
    """Nạp dữ liệu liên quan trước khi chạy các quy tắc thi."""
    if not student_exists_from_repo(db, student_id):
        raise ResourceNotFoundError("Student not found !")
    if not subject_exists_from_repo(db, subject_id):
        raise ResourceNotFoundError("Subject not found !")

    existing_rows = get_exam_attempts_from_repo(db, student_id, subject_id)
    existing_attempts = tuple(
        ExamAttempt(
            attempt=int(row["LANTHI"]),
            exam_date=(
                row["NGTHI"].date()
                if isinstance(row["NGTHI"], datetime)
                else row["NGTHI"]
            ),
            score=(
                Decimal(str(row["DIEM"]))
                if row["DIEM"] is not None
                else None
            )
        )
        for row in existing_rows
    )
    if (
        operation != "create"
        and not any(row.attempt == attempt for row in existing_attempts)
    ):
        raise ResourceNotFoundError("Exam result not found !")

    subject_completed = (
        operation != "delete"
        and subject_completed_before_exam_from_repo(
            db,
            student_id,
            subject_id,
            exam_date
        )
    )
    return ExamResultRuleContext(
        operation=operation,
        student_id=student_id,
        subject_id=subject_id,
        attempt=attempt,
        exam_date=exam_date,
        score=score,
        existing_attempts=existing_attempts,
        subject_completed=subject_completed
    )


def _validate_exam_result(context: ExamResultRuleContext) -> None:
    """Chạy các quy tắc thi trên dữ liệu đã nạp."""
    for rule in EXAM_RESULT_RULES:
        rule.validate(context)


def _persist_exam_result(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int,
        write_result: Callable[[], int]
) -> dict:
    """Ghi kết quả, cập nhật tổng kết và commit cùng một transaction."""
    try:
        affected_rows = write_result()
        if affected_rows == 0:
            raise ResourceNotFoundError("Exam result not found !")
        result = get_exam_result_from_repo(
            db,
            student_id,
            subject_id,
            attempt
        )
        if result is None:
            raise ResourceNotFoundError("Exam result not found !")
        refresh_student_exam_summary_from_repo(db, student_id)
        db.commit()
        return result
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Exam result violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def create_exam_result(db: Session, exam_result: ExamResultCreate) -> dict:
    """Tạo kết quả thi sau khi xác thực toàn bộ quy tắc."""
    context = _load_rule_context(
        db,
        "create",
        exam_result.MAHV,
        exam_result.MAMH,
        exam_result.LANTHI,
        exam_result.NGTHI,
        exam_result.DIEM
    )
    _validate_exam_result(context)
    return _persist_exam_result(
        db,
        exam_result.MAHV,
        exam_result.MAMH,
        exam_result.LANTHI,
        lambda: create_exam_result_from_repo(db, exam_result)
    )


def update_exam_result(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int,
        exam_result: ExamResultUpdate
) -> dict:
    """Cập nhật lần thi cuối cùng sau khi xác thực toàn bộ quy tắc."""
    context = _load_rule_context(
        db,
        "update",
        student_id,
        subject_id,
        attempt,
        exam_result.NGTHI,
        exam_result.DIEM
    )
    _validate_exam_result(context)
    return _persist_exam_result(
        db,
        student_id,
        subject_id,
        attempt,
        lambda: update_exam_result_from_repo(
            db,
            student_id,
            subject_id,
            attempt,
            exam_result
        )
    )


def delete_exam_result(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int
) -> None:
    """Xóa lần thi cuối cùng và tính lại tổng kết trong cùng transaction."""
    context = _load_rule_context(
        db,
        "delete",
        student_id,
        subject_id,
        attempt,
        None,
        None
    )
    _validate_exam_result(context)
    try:
        affected_rows = delete_exam_result_from_repo(
            db,
            student_id,
            subject_id,
            attempt
        )
        if affected_rows == 0:
            raise ResourceNotFoundError("Exam result not found !")
        refresh_student_exam_summary_from_repo(db, student_id)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Exam result violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise
