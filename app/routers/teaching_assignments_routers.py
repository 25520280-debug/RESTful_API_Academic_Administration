from datetime import date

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
from app.schemas.general_schemas import MessageResponse
from app.schemas.teaching_assignments_schemas import (
    TeachingAssignmentCreate,
    TeachingAssignmentListResponse,
    TeachingAssignmentResponse
)
from app.services.teaching_assignments_services import (
    create_assignment,
    delete_assignment,
    get_all_assignments,
    get_assignment_by_id,
    update_assignment
)

router = APIRouter()


@router.get(
    "/",
    response_model=TeachingAssignmentListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_assignments(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        magv: str | None = Query(default=None, max_length=4),
        malop: str | None = Query(default=None, max_length=3),
        mamh: str | None = Query(default=None, max_length=10),
        hocky: int | None = Query(default=None, ge=1, le=3),
        nam: int | None = Query(default=None, ge=1, le=32767)
):
    """ Endpoint truy xuất phân công giảng dạy. """
    return get_all_assignments(db, skip, limit, magv, malop, mamh, hocky, nam)


@router.get(
    "/search",
    response_model=TeachingAssignmentListResponse,
    dependencies=[Depends(require_business_read)]
)
def search_assignments(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        magv: str | None = Query(default=None, max_length=4),
        malop: str | None = Query(default=None, max_length=3),
        mamh: str | None = Query(default=None, max_length=10),
        hocky: int | None = Query(default=None, ge=1, le=3),
        nam: int | None = Query(default=None, ge=1, le=32767)
):
    """ Endpoint tìm kiếm phân công giảng dạy. """
    return get_all_assignments(db, skip, limit, magv, malop, mamh, hocky, nam)


@router.get(
    "/{class_id}/{subject_id}",
    response_model=TeachingAssignmentResponse,
    dependencies=[Depends(require_business_read)]
)
def get_assignment(
        class_id: str,
        subject_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất phân công giảng dạy. """
    try:
        return get_assignment_by_id(db, class_id, subject_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_assignment(
        malop: str = Query(..., min_length=3, max_length=3),
        mamh: str = Query(..., min_length=1, max_length=10),
        magv: str | None = Query(default=None, max_length=4),
        hocky: int = Query(..., ge=1, le=3),
        nam: int = Query(..., ge=1, le=32767),
        tungay: date = Query(...),
        denngay: date = Query(...),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint tạo phân công giảng dạy mới. """
    assignment = TeachingAssignmentCreate(
        MALOP=malop,
        MAMH=mamh,
        MAGV=magv,
        HOCKY=hocky,
        NAM=nam,
        TUNGAY=tungay,
        DENNGAY=denngay
    )
    try:
        create_assignment(db, assignment)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Teaching assignment created successfully !"}


@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_assignment(
        malop: str = Query(..., min_length=3, max_length=3),
        mamh: str = Query(..., min_length=1, max_length=10),
        magv: str | None = Query(default=None, max_length=4),
        hocky: int = Query(..., ge=1, le=3),
        nam: int = Query(..., ge=1, le=32767),
        tungay: date = Query(...),
        denngay: date = Query(...),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint cập nhật phân công giảng dạy. """
    assignment = TeachingAssignmentCreate(
        MALOP=malop,
        MAMH=mamh,
        MAGV=magv,
        HOCKY=hocky,
        NAM=nam,
        TUNGAY=tungay,
        DENNGAY=denngay
    )
    try:
        update_assignment(db, assignment)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Teaching assignment updated successfully !"}


@router.delete(
    "/{class_id}/{subject_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_assignment_endpoint(
        class_id: str,
        subject_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint xóa phân công giảng dạy. """
    try:
        delete_assignment(db, class_id, subject_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Teaching assignment deleted successfully !"}
