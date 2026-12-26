from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import (
    require_business_create,
    require_business_delete,
    require_business_read,
    require_business_update
)
from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.database import get_db
from app.routers.general_routers import http_exception_for_error
from app.schemas.exam_results_schemas import (
    ExamResultCreate,
    ExamResultListResponse,
    ExamResultResponse,
    ExamResultUpdate
)
from app.schemas.general_schemas import MessageResponse
from app.services.exam_results_services import (
    create_exam_result,
    delete_exam_result,
    get_all_exam_results,
    get_exam_result_by_id,
    update_exam_result
)

router = APIRouter()


@router.get(
    "/",
    response_model=ExamResultListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_exam_results(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        mahv: str | None = Query(default=None, max_length=5),
        mamh: str | None = Query(default=None, max_length=10),
        kqua: str | None = Query(default=None, max_length=9),
        diem_tu: float | None = Query(default=None, ge=0, le=10),
        diem_den: float | None = Query(default=None, ge=0, le=10)
):
    try:
        return get_all_exam_results(
            db, skip, limit, mahv, mamh, kqua, diem_tu, diem_den
        )
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=ExamResultResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_exam_result(
        exam_result: ExamResultCreate,
        db: Session = Depends(get_db)
):
    try:
        return create_exam_result(db, exam_result)
    except (
        DuplicateResourceError,
        InvalidInputError,
        ResourceConflictError,
        ResourceNotFoundError
    ) as error:
        raise http_exception_for_error(error) from error


@router.put(
    "/{student_id}/{subject_id}",
    response_model=ExamResultResponse,
    dependencies=[Depends(require_business_update)]
)
def put_exam_result(
        student_id: str,
        subject_id: str,
        exam_result: ExamResultUpdate,
        db: Session = Depends(get_db)
):
    try:
        return update_exam_result(db, student_id, subject_id, exam_result)
    except (
        InvalidInputError,
        ResourceConflictError,
        ResourceNotFoundError
    ) as error:
        raise http_exception_for_error(error) from error


@router.delete(
    "/{student_id}/{subject_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_exam_result_endpoint(
        student_id: str,
        subject_id: str,
        db: Session = Depends(get_db)
):
    try:
        delete_exam_result(db, student_id, subject_id)
    except (ResourceConflictError, ResourceNotFoundError) as error:
        raise http_exception_for_error(error) from error
    return {"message": "Exam result deleted successfully !"}


@router.get(
    "/{student_id}/{subject_id}",
    response_model=ExamResultResponse,
    dependencies=[Depends(require_business_read)]
)
def get_exam_result(
        student_id: str,
        subject_id: str,
        db: Session = Depends(get_db)
):
    try:
        return get_exam_result_by_id(db, student_id, subject_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
