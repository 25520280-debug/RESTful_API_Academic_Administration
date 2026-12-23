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
from app.schemas.classes_schemas import (
    ClassCreate,
    ClassListResponse,
    ClassResponse
)
from app.schemas.general_schemas import MessageResponse
from app.services.classes_services import (
    create_class,
    delete_class,
    get_all_classes,
    get_class_by_id,
    search_classes,
    update_class
)

router = APIRouter()


@router.get(
    "/",
    response_model=ClassListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_classes(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100)
):
    """ Endpoint truy xuất lớp học. """
    return get_all_classes(db, skip, limit)


@router.get(
    "/search",
    response_model=list[ClassResponse],
    dependencies=[Depends(require_business_read)]
)
def search_classes_endpoint(
        keyword: str = Query(min_length=1),
        db: Session = Depends(get_db)
):
    """ Endpoint tìm kiếm lớp học. """
    try:
        return search_classes(db, keyword)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.get(
    "/{class_id}",
    response_model=ClassResponse,
    dependencies=[Depends(require_business_read)]
)
def get_class(
        class_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất lớp học. """
    try:
        return get_class_by_id(db, class_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_class(
        malop: str = Query(..., min_length=3, max_length=3),
        tenlop: str = Query(..., min_length=1, max_length=40),
        trglop: str | None = Query(default=None, max_length=5),
        magvcn: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint tạo lớp học mới. """
    class_data = ClassCreate(
        MALOP=malop,
        TENLOP=tenlop,
        TRGLOP=trglop,
        MAGVCN=magvcn
    )
    try:
        create_class(db, class_data)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Class created successfully !"}


@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_class(
        malop: str = Query(..., min_length=3, max_length=3),
        tenlop: str = Query(..., min_length=1, max_length=40),
        trglop: str | None = Query(default=None, max_length=5),
        magvcn: str | None = Query(default=None, max_length=4),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint cập nhật lớp học. """
    class_data = ClassCreate(
        MALOP=malop,
        TENLOP=tenlop,
        TRGLOP=trglop,
        MAGVCN=magvcn
    )
    try:
        update_class(db, class_data)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Class updated successfully !"}


@router.delete(
    "/{class_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_class_endpoint(
        class_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint xóa lớp học. """
    try:
        delete_class(db, class_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Class deleted successfully !"}
