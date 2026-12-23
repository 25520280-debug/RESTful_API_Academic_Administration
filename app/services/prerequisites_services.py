from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.prerequisites_repositories import (
    count_prerequisites_from_repo,
    create_prerequisite_from_repo,
    delete_prerequisite_from_repo,
    get_dependent_assignments_without_valid_prerequisite,
    get_prerequisites_for_subject,
    get_prerequisites_from_repo,
    prerequisite_exists,
    subject_exists,
    update_prerequisite_from_repo
)
from app.schemas.prerequisites_schemas import PrerequisiteCreate, PrerequisiteUpdate
from app.services.general_services import build_paginated_response


def get_all_prerequisites(
        db: Session,
        skip: int = 0,
        limit: int = 10,
        subject_id: str | None = None,
        prerequisite_id: str | None = None
) -> dict:
    """ Hàm kiểm tra danh sách môn học tiên quyết. """
    filters = (subject_id, prerequisite_id)
    return build_paginated_response(
        count_prerequisites_from_repo(db, *filters),
        skip,
        limit,
        get_prerequisites_from_repo(db, skip, limit, *filters),
        "prerequisites"
    )


def get_prerequisites_by_subject(db: Session, subject_id: str) -> list[dict]:
    """ Hàm truy xuất môn học tiên quyết. """
    if not subject_exists(db, subject_id):
        raise ResourceNotFoundError("Subject not found !")
    return get_prerequisites_for_subject(db, subject_id)


def _validate_pair(db: Session, prerequisite: PrerequisiteCreate) -> None:
    """ Hàm kiểm tra dữ liệu môn học tiên quyết. """
    if prerequisite.MAMH == prerequisite.MAMH_TRUOC:
        raise InvalidInputError("A subject cannot be its own prerequisite !")
    if not subject_exists(db, prerequisite.MAMH):
        raise ResourceNotFoundError("Subject not found !")
    if not subject_exists(db, prerequisite.MAMH_TRUOC):
        raise ResourceNotFoundError("Prerequisite subject not found !")


def _validate_pair_conflicts(
        db: Session,
        prerequisite: PrerequisiteCreate,
        exclude_pair: tuple[str, str] | None = None
) -> None:
    if prerequisite_exists(
        db,
        prerequisite.MAMH,
        prerequisite.MAMH_TRUOC,
        exclude_pair
    ):
        raise DuplicateResourceError("Prerequisite relation already exists !")
    if prerequisite_exists(
        db,
        prerequisite.MAMH_TRUOC,
        prerequisite.MAMH,
        exclude_pair
    ):
        raise ResourceConflictError("Reciprocal prerequisite relation already exists !")


def _validate_relation_schedule(
        db: Session,
        prerequisite: PrerequisiteCreate
) -> None:
    invalid_assignments = get_dependent_assignments_without_valid_prerequisite(
        db,
        prerequisite.MAMH,
        prerequisite.MAMH_TRUOC
    )
    if invalid_assignments:
        raise ResourceConflictError(
            "Prerequisite relation conflicts with existing teaching assignments !"
        )


def create_prerequisite(db: Session, prerequisite: PrerequisiteCreate) -> None:
    """ Hàm tạo dữ liệu môn học tiên quyết mới. """
    _validate_pair(db, prerequisite)
    _validate_pair_conflicts(db, prerequisite)
    _validate_relation_schedule(db, prerequisite)
    try:
        create_prerequisite_from_repo(db, prerequisite)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Prerequisite relation violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def update_prerequisite(db: Session, prerequisite: PrerequisiteUpdate) -> None:
    """ Hàm cập nhật dữ liệu môn học tiên quyết. """
    old_pair = (prerequisite.OLD_MAMH, prerequisite.OLD_MAMH_TRUOC)
    if not prerequisite_exists(db, *old_pair):
        raise ResourceNotFoundError("Prerequisite relation not found !")
    _validate_pair(
        db,
        PrerequisiteCreate(MAMH=prerequisite.MAMH, MAMH_TRUOC=prerequisite.MAMH_TRUOC)
    )
    new_prerequisite = PrerequisiteCreate(
        MAMH=prerequisite.MAMH,
        MAMH_TRUOC=prerequisite.MAMH_TRUOC
    )
    _validate_pair_conflicts(db, new_prerequisite, exclude_pair=old_pair)
    _validate_relation_schedule(db, new_prerequisite)
    try:
        affected_rows = update_prerequisite_from_repo(db, prerequisite)
        if affected_rows == 0:
            raise ResourceNotFoundError("Prerequisite relation not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Prerequisite relation violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def delete_prerequisite(db: Session, subject_id: str, prerequisite_id: str) -> None:
    """ Hàm xóa dữ liệu môn học tiên quyết. """
    try:
        affected_rows = delete_prerequisite_from_repo(db, subject_id, prerequisite_id)
        if affected_rows == 0:
            raise ResourceNotFoundError("Prerequisite relation not found !")
        db.commit()
    except Exception:
        db.rollback()
        raise
