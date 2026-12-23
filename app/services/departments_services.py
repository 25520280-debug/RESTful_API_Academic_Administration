from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.departments_repositories import (
    count_all_departments,
    create_department_from_repo,
    delete_department_from_repo,
    department_has_dependencies,
    department_head_is_qualified,
    get_department_from_repo,
    get_departments_from_repo,
    search_departments_from_repo,
    update_department_from_repo
)
from app.schemas.departments_schemas import DepartmentCreate
from app.services.general_services import build_paginated_response


def get_all_departments(db: Session, skip: int = 0, limit: int = 10) -> dict:
    """ Hàm kiểm tra danh sách khoa. """
    return build_paginated_response(
        count_all_departments(db),
        skip,
        limit,
        get_departments_from_repo(db, skip, limit),
        "departments"
    )


def get_department_by_id(db: Session, department_id: str) -> dict:
    """ Hàm truy xuất khoa. """
    department = get_department_from_repo(db, department_id)
    if department is None:
        raise ResourceNotFoundError("Department not found !")
    return department


def search_departments(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất khoa. """
    keyword = keyword.strip()
    if not keyword:
        raise InvalidInputError("Invalid search keyword !")
    return search_departments_from_repo(db, keyword)


def create_department(db: Session, department: DepartmentCreate) -> None:
    """ Hàm tạo dữ liệu khoa mới. """
    if get_department_from_repo(db, department.MAKHOA) is not None:
        raise DuplicateResourceError("Department already exists !")
    if department.TRGKHOA is not None:
        raise InvalidInputError(
            "Create the department without a head, then assign a qualified teacher."
        )
    try:
        create_department_from_repo(db, department)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Department violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def update_department(db: Session, department: DepartmentCreate) -> None:
    """ Hàm cập nhật dữ liệu khoa. """
    if get_department_from_repo(db, department.MAKHOA) is None:
        raise ResourceNotFoundError("Department not found !")
    if department.TRGKHOA and not department_head_is_qualified(
        db, department.TRGKHOA, department.MAKHOA
    ):
        raise InvalidInputError(
            "Department head must be a TS/PTS teacher in this department !"
        )
    try:
        affected_rows = update_department_from_repo(db, department)
        if affected_rows == 0:
            raise ResourceNotFoundError("Department not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Department violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def delete_department(db: Session, department_id: str) -> None:
    """ Hàm xóa dữ liệu khoa. """
    if get_department_from_repo(db, department_id) is None:
        raise ResourceNotFoundError("Department not found !")
    if department_has_dependencies(db, department_id):
        raise ResourceConflictError("Cannot delete a department with dependent records !")
    try:
        affected_rows = delete_department_from_repo(db, department_id)
        if affected_rows == 0:
            raise ResourceNotFoundError("Department not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Department is referenced by other records !") from error
    except Exception:
        db.rollback()
        raise
