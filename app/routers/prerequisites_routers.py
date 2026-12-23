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
from app.schemas.prerequisites_schemas import (
    PrerequisiteCreate,
    PrerequisiteListResponse,
    PrerequisiteResponse,
    PrerequisiteUpdate
)
from app.schemas.general_schemas import MessageResponse
from app.services.prerequisites_services import (
    create_prerequisite,
    delete_prerequisite,
    get_all_prerequisites,
    get_prerequisites_by_subject,
    update_prerequisite
)

router = APIRouter()


@router.get(
    "/",
    response_model=PrerequisiteListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_prerequisites(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        mamh: str | None = Query(default=None, max_length=10),
        mamh_truoc: str | None = Query(default=None, max_length=10)
):
    """ Endpoint truy xuất môn học tiên quyết. """
    return get_all_prerequisites(db, skip, limit, mamh, mamh_truoc)


@router.get(
    "/search",
    response_model=PrerequisiteListResponse,
    dependencies=[Depends(require_business_read)]
)
def search_prerequisites(
        db: Session = Depends(get_db),
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=10, ge=1, le=100),
        mamh: str | None = Query(default=None, max_length=10),
        mamh_truoc: str | None = Query(default=None, max_length=10)
):
    """ Endpoint tìm kiếm môn học tiên quyết. """
    return get_all_prerequisites(db, skip, limit, mamh, mamh_truoc)


@router.get(
    "/{subject_id}",
    response_model=list[PrerequisiteResponse],
    dependencies=[Depends(require_business_read)]
)
def get_subject_prerequisites(
        subject_id: str,
        db: Session = Depends(get_db)
):
    """ Endpoint truy xuất môn học tiên quyết. """
    try:
        return get_prerequisites_by_subject(db, subject_id)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_prerequisite(
        mamh: str = Query(..., min_length=1, max_length=10),
        mamh_truoc: str = Query(..., min_length=1, max_length=10),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint tạo môn học tiên quyết mới. """
    prerequisite = PrerequisiteCreate(
        MAMH=mamh,
        MAMH_TRUOC=mamh_truoc
    )
    try:
        create_prerequisite(db, prerequisite)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Prerequisite relation created successfully !"}


@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_prerequisite(
        old_mamh: str = Query(..., min_length=1, max_length=10),
        old_mamh_truoc: str = Query(..., min_length=1, max_length=10),
        mamh: str = Query(..., min_length=1, max_length=10),
        mamh_truoc: str = Query(..., min_length=1, max_length=10),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint cập nhật môn học tiên quyết. """
    prerequisite = PrerequisiteUpdate(
        OLD_MAMH=old_mamh,
        OLD_MAMH_TRUOC=old_mamh_truoc,
        MAMH=mamh,
        MAMH_TRUOC=mamh_truoc
    )
    try:
        update_prerequisite(db, prerequisite)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    except DuplicateResourceError as error:
        raise http_exception_for_error(error) from error
    except ResourceConflictError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Prerequisite relation updated successfully !"}


@router.delete(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_prerequisite_endpoint(
        mamh: str = Query(..., min_length=1, max_length=10),
        mamh_truoc: str = Query(..., min_length=1, max_length=10),
        *,
        db: Session = Depends(get_db)
):
    """ Endpoint xóa môn học tiên quyết. """
    try:
        delete_prerequisite(db, mamh, mamh_truoc)
    except ResourceNotFoundError as error:
        raise http_exception_for_error(error) from error
    return {"message": "Prerequisite relation deleted successfully !"}
