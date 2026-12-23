from fastapi import APIRouter, Depends, Path, Query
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


def _read_filters(
        db: Session,
        skip: int,
        limit: int,
        mahv: str | None,
        mamh: str | None,
        lanthi: int | None,
        kqua: str | None,
        diem_tu: float | None,
        diem_den: float | None
):
    """ Hàm xử lý bộ lọc kết quả thi. """
    return get_all_exam_results(
        db, skip, limit, mahv, mamh, lanthi, kqua, diem_tu, diem_den
    )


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
        lanthi: int | None = Query(default=None, ge=1, le=3),
        kqua: str | None = Query(default=None, max_length=9),
        diem_tu: float | None = Query(default=None, ge=0, le=10),
        diem_den: float | None = Query(default=None, ge=0, le=10)
):
    """ Endpoint truy xuất kết quả thi. """
    try:
        return _read_filters(db, skip, limit, mahv, mamh, lanthi, kqua, diem_tu, diem_den)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.get(
    "/search",
    response_model=ExamResultListResponse,
    dependencies=[Depends(require_business_read)]
)
def search_exam_results(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        mahv: str | None = Query(default=None, max_length=5),
        mamh: str | None = Query(default=None, max_length=10),
        lanthi: int | None = Query(default=None, ge=1, le=3),
        kqua: str | None = Query(default=None, max_length=9),
        diem_tu: float | None = Query(default=None, ge=0, le=10),
        diem_den: float | None = Query(default=None, ge=0, le=10)
):
    """ Endpoint tìm kiếm kết quả thi. """
    try:
        return _read_filters(db, skip, limit, mahv, mamh, lanthi, kqua, diem_tu, diem_den)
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
    """Endpoint tạo kết quả thi."""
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
    "/{student_id}/{subject_id}/{attempt}",
    response_model=ExamResultResponse,
    dependencies=[Depends(require_business_update)]
)
def put_exam_result(
        student_id: str,
        subject_id: str,
        attempt: int = Path(ge=1, le=3),
        *,
        exam_result: ExamResultUpdate,
        db: Session = Depends(get_db)
):
    """Endpoint cập nhật lần thi cuối cùng."""
    try:
        return update_exam_result(
            db,
            student_id,
            subject_id,
            attempt,
            exam_result
        )
    except (
        InvalidInputError,
        ResourceConflictError,
        ResourceNotFoundError
    ) as error:
        raise http_exception_for_error(error) from error


@router.delete(
    "/{student_id}/{subject_id}/{attempt}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_exam_result_endpoint(
        student_id: str,
        subject_id: str,
        attempt: int = Path(ge=1, le=3),
        db: Session = Depends(get_db)
):
    """Endpoint xóa lần thi cuối cùng, chỉ dành cho Admin."""
    try:
        delete_exam_result(db, student_id, subject_id, attempt)
    except (ResourceConflictError, ResourceNotFoundError) as error:
        raise http_exception_for_error(error) from error
    return {"message": "Exam result deleted successfully !"}


@router.get(
    "/{student_id}/{subject_id}/{attempt}",
    response_model=ExamResultResponse,
    dependencies=[Depends(require_business_read)]
)
def get_exam_result(
        student_id: str,
        subject_id: str,
        attempt: int,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất kết quả thi. """
    try:
        return get_exam_result_by_id(db, student_id, subject_id, attempt)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
