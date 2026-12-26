from decimal import Decimal

from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.exam_results_queries import (
    count_exam_results_from_repo,
    create_exam_result_from_repo,
    delete_exam_result_from_repo,
    get_exam_result_from_repo,
    get_exam_results_from_repo,
    refresh_student_exam_summary_from_repo,
    student_exists_from_repo,
    subject_exists_from_repo,
    update_exam_result_from_repo
)
from app.schemas.exam_results_schemas import ExamResultCreate, ExamResultUpdate
from app.services.general_services import build_paginated_response


def get_all_exam_results(
        db: Session,
        skip: int = 0,
        limit: int = 10,
        student_id: str | None = None,
        subject_id: str | None = None,
        outcome: str | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> dict:
    if min_score is not None and max_score is not None and min_score > max_score:
        raise InvalidInputError("Minimum score cannot exceed maximum score !")
    filters = (student_id, subject_id, outcome, min_score, max_score)
    return build_paginated_response(
        count_exam_results_from_repo(db, *filters),
        skip,
        limit,
        get_exam_results_from_repo(db, skip, limit, *filters),
        "exam_results"
    )


def get_exam_result_by_id(db: Session, student_id: str, subject_id: str) -> dict:
    result = get_exam_result_from_repo(db, student_id, subject_id)
    if result is None:
        raise ResourceNotFoundError("Exam result not found !")
    return result


def _ensure_references_exist(db: Session, student_id: str, subject_id: str) -> None:
    if not student_exists_from_repo(db, student_id):
        raise ResourceNotFoundError("Student not found !")
    if not subject_exists_from_repo(db, subject_id):
        raise ResourceNotFoundError("Subject not found !")


def _persist_exam_result(
        db: Session,
        student_id: str,
        subject_id: str,
        write_result
) -> dict:
    try:
        if write_result() == 0:
            raise ResourceNotFoundError("Exam result not found !")
        result = get_exam_result_from_repo(db, student_id, subject_id)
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
    _ensure_references_exist(db, exam_result.MAHV, exam_result.MAMH)
    if get_exam_result_from_repo(db, exam_result.MAHV, exam_result.MAMH) is not None:
        raise DuplicateResourceError("Exam result already exists for this student and subject !")
    if not Decimal("0") <= exam_result.DIEM <= Decimal("10"):
        raise InvalidInputError("Score must be between 0 and 10 !")
    return _persist_exam_result(
        db,
        exam_result.MAHV,
        exam_result.MAMH,
        lambda: create_exam_result_from_repo(db, exam_result)
    )


def update_exam_result(
        db: Session,
        student_id: str,
        subject_id: str,
        exam_result: ExamResultUpdate
) -> dict:
    _ensure_references_exist(db, student_id, subject_id)
    if get_exam_result_from_repo(db, student_id, subject_id) is None:
        raise ResourceNotFoundError("Exam result not found !")
    return _persist_exam_result(
        db,
        student_id,
        subject_id,
        lambda: update_exam_result_from_repo(
            db, student_id, subject_id, exam_result
        )
    )


def delete_exam_result(db: Session, student_id: str, subject_id: str) -> None:
    _ensure_references_exist(db, student_id, subject_id)
    try:
        if delete_exam_result_from_repo(db, student_id, subject_id) == 0:
            raise ResourceNotFoundError("Exam result not found !")
        refresh_student_exam_summary_from_repo(db, student_id)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Exam result violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise
