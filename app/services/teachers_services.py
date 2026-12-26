from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.teachers_repositories import (
    count_teachers_from_repo,
    create_teacher_from_repo,
    delete_teacher_from_repo,
    department_exists,
    get_teacher_from_repo,
    get_teachers_from_repo,
    search_teachers_from_repo,
    teacher_is_department_head,
    update_teacher_from_repo
)
from app.schemas.teachers_schemas import TeacherCreate
from app.services.general_services import build_paginated_response

_ALLOWED_GENDERS = {"Nam", "Nữ"}


def _validate_teacher(teacher: TeacherCreate) -> None:
    """ Hàm kiểm tra dữ liệu giáo viên. """
    if teacher.GIOITINH is not None and teacher.GIOITINH not in _ALLOWED_GENDERS:
        raise InvalidInputError("Invalid teacher gender !")
    if teacher.MUCLUONG is not None and teacher.MUCLUONG < 0:
        raise InvalidInputError("Salary cannot be negative !")


def get_all_teachers(
        db: Session,
        skip: int = 0,
        limit: int = 10,
        department_id: str | None = None,
        degree: str | None = None,
        academic_title: str | None = None
) -> dict:
    """ Hàm kiểm tra danh sách giáo viên. """
    filters = (department_id, degree, academic_title)
    return build_paginated_response(
        count_teachers_from_repo(db, *filters),
        skip,
        limit,
        get_teachers_from_repo(db, skip, limit, *filters),
        "teachers"
    )


def get_teacher_by_id(db: Session, teacher_id: str) -> dict:
    """ Hàm truy xuất giáo viên. """
    teacher = get_teacher_from_repo(db, teacher_id)
    if teacher is None:
        raise ResourceNotFoundError("Teacher not found !")
    return teacher


def search_teachers(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất giáo viên. """
    keyword = keyword.strip()
    if not keyword:
        raise InvalidInputError("Invalid search keyword !")
    return search_teachers_from_repo(db, keyword)


def _validate_department(db: Session, teacher: TeacherCreate) -> None:
    """ Hàm kiểm tra dữ liệu giáo viên. """
    if teacher.MAKHOA and not department_exists(db, teacher.MAKHOA):
        raise ResourceNotFoundError("Department not found !")


def _validate_department_head_assignment(
        db: Session,
        current_teacher: dict,
        teacher: TeacherCreate
) -> None:
    if (
        teacher.MAKHOA != current_teacher["MAKHOA"]
        and teacher_is_department_head(db, teacher.MAGV)
    ):
        raise ResourceConflictError(
            "Replace the department head before changing the teacher's department !"
        )


def create_teacher(db: Session, teacher: TeacherCreate) -> None:
    """ Hàm tạo dữ liệu giáo viên mới. """
    if get_teacher_from_repo(db, teacher.MAGV) is not None:
        raise DuplicateResourceError("Teacher already exists !")
    _validate_teacher(teacher)
    _validate_department(db, teacher)
    try:
        create_teacher_from_repo(db, teacher)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Teacher violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def update_teacher(db: Session, teacher: TeacherCreate) -> None:
    """ Hàm cập nhật dữ liệu giáo viên. """
    current_teacher = get_teacher_from_repo(db, teacher.MAGV)
    if current_teacher is None:
        raise ResourceNotFoundError("Teacher not found !")
    _validate_teacher(teacher)
    _validate_department(db, teacher)
    _validate_department_head_assignment(db, current_teacher, teacher)
    try:
        affected_rows = update_teacher_from_repo(db, teacher)
        if affected_rows == 0:
            raise ResourceNotFoundError("Teacher not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Teacher violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def delete_teacher(db: Session, teacher_id: str) -> None:
    """ Hàm xóa dữ liệu giáo viên. """
    if get_teacher_from_repo(db, teacher_id) is None:
        raise ResourceNotFoundError("Teacher not found !")
    if teacher_is_department_head(db, teacher_id):
        raise ResourceConflictError("Cannot delete a teacher with dependent records !")
    try:
        affected_rows = delete_teacher_from_repo(db, teacher_id)
        if affected_rows == 0:
            raise ResourceNotFoundError("Teacher not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Teacher is referenced by other records !") from error
    except Exception:
        db.rollback()
        raise
