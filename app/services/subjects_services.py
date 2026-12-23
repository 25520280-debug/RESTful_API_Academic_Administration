from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.subjects_repositories import (
    count_all_subjects,
    create_subject_from_repo,
    delete_subject_from_repo,
    department_exists,
    get_subject_from_repo,
    get_subjects_from_repo,
    search_subjects_from_repo,
    subject_has_dependencies,
    subject_has_incompatible_assignments,
    update_subject_from_repo
)
from app.schemas.subjects_schemas import SubjectCreate
from app.services.general_services import build_paginated_response


def get_all_subjects(db: Session, skip: int = 0, limit: int = 10) -> dict:
    """ Hàm kiểm tra danh sách môn học. """
    return build_paginated_response(
        count_all_subjects(db),
        skip,
        limit,
        get_subjects_from_repo(db, skip, limit),
        "subjects"
    )


def get_subject_by_id(db: Session, subject_id: str) -> dict:
    """ Hàm truy xuất môn học. """
    subject = get_subject_from_repo(db, subject_id)
    if subject is None:
        raise ResourceNotFoundError("Subject not found !")
    return subject


def search_subjects(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất môn học. """
    keyword = keyword.strip()
    if not keyword:
        raise InvalidInputError("Invalid search keyword !")
    return search_subjects_from_repo(db, keyword)


def _validate_subject(db: Session, subject: SubjectCreate) -> None:
    """ Hàm kiểm tra dữ liệu môn học. """
    if (
        subject.TCLT is not None
        and subject.TCTH is not None
        and abs(subject.TCLT - subject.TCTH) > 3
    ):
        raise InvalidInputError("Difference between theoretical and practical credits cannot exceed 3 !")
    if subject.MAKHOA and not department_exists(db, subject.MAKHOA):
        raise ResourceNotFoundError("Department not found !")


def create_subject(db: Session, subject: SubjectCreate) -> None:
    """ Hàm tạo dữ liệu môn học mới. """
    if get_subject_from_repo(db, subject.MAMH) is not None:
        raise DuplicateResourceError("Subject already exists !")
    _validate_subject(db, subject)
    try:
        create_subject_from_repo(db, subject)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Subject violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def update_subject(db: Session, subject: SubjectCreate) -> None:
    """ Hàm cập nhật dữ liệu môn học. """
    current_subject = get_subject_from_repo(db, subject.MAMH)
    if current_subject is None:
        raise ResourceNotFoundError("Subject not found !")
    _validate_subject(db, subject)
    if (
        subject.MAKHOA != current_subject["MAKHOA"]
        and subject_has_incompatible_assignments(db, subject.MAMH, subject.MAKHOA)
    ):
        raise ResourceConflictError(
            "Subject department conflicts with existing teaching assignments !"
        )
    try:
        affected_rows = update_subject_from_repo(db, subject)
        if affected_rows == 0:
            raise ResourceNotFoundError("Subject not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Subject violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def delete_subject(db: Session, subject_id: str) -> None:
    """ Hàm xóa dữ liệu môn học. """
    if get_subject_from_repo(db, subject_id) is None:
        raise ResourceNotFoundError("Subject not found !")
    if subject_has_dependencies(db, subject_id):
        raise ResourceConflictError("Cannot delete a subject with dependent records !")
    try:
        affected_rows = delete_subject_from_repo(db, subject_id)
        if affected_rows == 0:
            raise ResourceNotFoundError("Subject not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Subject is referenced by other records !") from error
    except Exception:
        db.rollback()
        raise
