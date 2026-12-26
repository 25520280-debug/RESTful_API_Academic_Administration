from datetime import date
from decimal import Decimal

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
from app.schemas.teachers_schemas import (
    TeacherCreate,
    TeacherListResponse,
    TeacherResponse
)
from app.services.teachers_services import (
    create_teacher,
    delete_teacher,
    get_all_teachers,
    get_teacher_by_id,
    search_teachers,
    update_teacher
)

router = APIRouter()


@router.get(
    "/",
    response_model=TeacherListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_teachers(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        makhoa: str | None = Query(default=None, max_length=4),
        hocvi: str | None = Query(default=None, max_length=10),
        hocham: str | None = Query(default=None, max_length=10)
):
    """ Endpoint truy xuất giáo viên. """
    return get_all_teachers(db, skip, limit, makhoa, hocvi, hocham)


@router.get(
    "/search",
    response_model=list[TeacherResponse],
    dependencies=[Depends(require_business_read)]
)
def search_teachers_endpoint(
        keyword: str = Query(min_length=1),
        db: Session = Depends(get_db)
):
    """ Endpoint tìm kiếm giáo viên. """
    try:
        return search_teachers(db, keyword)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.get(
    "/{teacher_id}",
    response_model=TeacherResponse,
    dependencies=[Depends(require_business_read)]
)
def get_teacher(
        teacher_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất giáo viên. """
    try:
        return get_teacher_by_id(db, teacher_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_teacher(
        magv: str = Query(..., min_length=4, max_length=4),
        hoten: str = Query(..., min_length=1, max_length=40),
        hocvi: str | None = Query(default=None, max_length=10),
        hocham: str | None = Query(default=None, max_length=10),
        gioitinh: str | None = Query(default=None, max_length=3),
        ngsinh: date | None = Query(default=None),
        ngvl: date | None = Query(default=None),
        heso: Decimal | None = Query(default=None),
        mucluong: Decimal | None = Query(
            default=None,
            ge=0,
            description="Lương theo đồng Việt Nam (VND), số nguyên."
        ),
        makhoa: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint tạo giáo viên mới. """
    teacher = TeacherCreate(
        MAGV=magv,
        HOTEN=hoten,
        HOCVI=hocvi,
        HOCHAM=hocham,
        GIOITINH=gioitinh,
        NGSINH=ngsinh,
        NGVL=ngvl,
        HESO=heso,
        MUCLUONG=mucluong,
        MAKHOA=makhoa
    )
    try:
        create_teacher(db, teacher)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Teacher created successfully !"}


@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_teacher(
        magv: str = Query(..., min_length=4, max_length=4),
        hoten: str = Query(..., min_length=1, max_length=40),
        hocvi: str | None = Query(default=None, max_length=10),
        hocham: str | None = Query(default=None, max_length=10),
        gioitinh: str | None = Query(default=None, max_length=3),
        ngsinh: date | None = Query(default=None),
        ngvl: date | None = Query(default=None),
        heso: Decimal | None = Query(default=None),
        mucluong: Decimal | None = Query(
            default=None,
            ge=0,
            description="Lương theo đồng Việt Nam (VND), số nguyên."
        ),
        makhoa: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint cập nhật giáo viên. """
    teacher = TeacherCreate(
        MAGV=magv,
        HOTEN=hoten,
        HOCVI=hocvi,
        HOCHAM=hocham,
        GIOITINH=gioitinh,
        NGSINH=ngsinh,
        NGVL=ngvl,
        HESO=heso,
        MUCLUONG=mucluong,
        MAKHOA=makhoa
    )
    try:
        update_teacher(db, teacher)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Teacher updated successfully !"}


@router.delete(
    "/{teacher_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_teacher_endpoint(
        teacher_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint xóa giáo viên. """
    try:
        delete_teacher(db, teacher_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Teacher deleted successfully !"}
