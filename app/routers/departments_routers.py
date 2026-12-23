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
from app.schemas.departments_schemas import (
    DepartmentCreate,
    DepartmentListResponse,
    DepartmentResponse
)
from app.schemas.general_schemas import MessageResponse
from app.services.departments_services import (
    create_department,
    delete_department,
    get_all_departments,
    get_department_by_id,
    search_departments,
    update_department
)

router = APIRouter()


@router.get(
    "/",
    response_model=DepartmentListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_departments(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100)
):
    """ Endpoint truy xuất khoa. """
    return get_all_departments(db, skip, limit)


@router.get(
    "/search",
    response_model=list[DepartmentResponse],
    dependencies=[Depends(require_business_read)]
)
def search_departments_endpoint(
        keyword: str = Query(min_length=1),
        db: Session = Depends(get_db)
):
    """ Endpoint tìm kiếm khoa. """
    try:
        return search_departments(db, keyword)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.get(
    "/{department_id}",
    response_model=DepartmentResponse,
    dependencies=[Depends(require_business_read)]
)
def get_department(
        department_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất khoa. """
    try:
        return get_department_by_id(db, department_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_department(
        makhoa: str = Query(..., min_length=1, max_length=4),
        tenkhoa: str = Query(..., min_length=1, max_length=40),
        ngtlap: date | None = Query(default=None),
        trgkhoa: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint tạo khoa mới. """
    department = DepartmentCreate(
        MAKHOA=makhoa,
        TENKHOA=tenkhoa,
        NGTLAP=ngtlap,
        TRGKHOA=trgkhoa
    )
    try:
        create_department(db, department)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Department created successfully !"}


@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_department(
        makhoa: str = Query(..., min_length=1, max_length=4),
        tenkhoa: str = Query(..., min_length=1, max_length=40),
        ngtlap: date | None = Query(default=None),
        trgkhoa: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint cập nhật khoa. """
    department = DepartmentCreate(
        MAKHOA=makhoa,
        TENKHOA=tenkhoa,
        NGTLAP=ngtlap,
        TRGKHOA=trgkhoa
    )
    try:
        update_department(db, department)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Department updated successfully !"}


@router.delete(
    "/{department_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_department_endpoint(
        department_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint xóa khoa. """
    try:
        delete_department(db, department_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Department deleted successfully !"}
