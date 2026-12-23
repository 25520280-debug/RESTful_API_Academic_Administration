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
from app.schemas.subjects_schemas import (
    SubjectCreate,
    SubjectListResponse,
    SubjectResponse
)
from app.services.subjects_services import (
    create_subject,
    delete_subject,
    get_all_subjects,
    get_subject_by_id,
    search_subjects,
    update_subject
)

router = APIRouter()


@router.get(
    "/",
    response_model=SubjectListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_subjects(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100)
):
    """ Endpoint truy xuất môn học. """
    return get_all_subjects(db, skip, limit)


@router.get(
    "/search",
    response_model=list[SubjectResponse],
    dependencies=[Depends(require_business_read)]
)
def search_subjects_endpoint(
        keyword: str = Query(min_length=1),
        db: Session = Depends(get_db)
):
    """ Endpoint tìm kiếm môn học. """
    try:
        return search_subjects(db, keyword)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.get(
    "/{subject_id}",
    response_model=SubjectResponse,
    dependencies=[Depends(require_business_read)]
)
def get_subject(
        subject_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất môn học. """
    try:
        return get_subject_by_id(db, subject_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_subject(
        mamh: str = Query(..., min_length=1, max_length=10),
        tenmh: str = Query(..., min_length=1, max_length=40),
        tclt: int | None = Query(default=None, ge=0, le=255),
        tcth: int | None = Query(default=None, ge=0, le=255),
        makhoa: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint tạo môn học mới. """
    subject = SubjectCreate(
        MAMH=mamh,
        TENMH=tenmh,
        TCLT=tclt,
        TCTH=tcth,
        MAKHOA=makhoa
    )
    try:
        create_subject(db, subject)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Subject created successfully !"}


@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_subject(
        mamh: str = Query(..., min_length=1, max_length=10),
        tenmh: str = Query(..., min_length=1, max_length=40),
        tclt: int | None = Query(default=None, ge=0, le=255),
        tcth: int | None = Query(default=None, ge=0, le=255),
        makhoa: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint cập nhật môn học. """
    subject = SubjectCreate(
        MAMH=mamh,
        TENMH=tenmh,
        TCLT=tclt,
        TCTH=tcth,
        MAKHOA=makhoa
    )
    try:
        update_subject(db, subject)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Subject updated successfully !"}


@router.delete(
    "/{subject_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_subject_endpoint(
        subject_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint xóa môn học. """
    try:
        delete_subject(db, subject_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Subject deleted successfully !"}
