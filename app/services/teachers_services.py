from datetime import date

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
    teacher_has_assignments,
    teacher_has_assignments_outside_department,
    teacher_is_department_head,
    teacher_salary_conflicts,
    update_teacher_from_repo
)
from app.schemas.teachers_schemas import TeacherCreate
from app.services.general_services import build_paginated_response

_ALLOWED_DEGREES = {"TS", "PTS", "Ths", "KS", "CN"}
_ALLOWED_GENDERS = {"Nam", "Nữ"}


def _validate_teacher(teacher: TeacherCreate) -> None:
    """ Hàm kiểm tra dữ liệu giáo viên. """
    if teacher.HOCVI is not None and teacher.HOCVI not in _ALLOWED_DEGREES:
        raise InvalidInputError("Invalid teacher degree !")
    if teacher.GIOITINH is not None and teacher.GIOITINH not in _ALLOWED_GENDERS:
        raise InvalidInputError("Invalid teacher gender !")
    if teacher.HESO is not None and teacher.HESO <= 0:
        raise InvalidInputError("Salary coefficient must be greater than zero !")
    if teacher.MUCLUONG is not None and teacher.MUCLUONG < 0:
        raise InvalidInputError("Salary cannot be negative !")
    if teacher.NGSINH and teacher.NGVL:
        earliest_start = date(
            teacher.NGSINH.year + 22,
            teacher.NGSINH.month,
            min(teacher.NGSINH.day, 28)
            if teacher.NGSINH.month == 2 and teacher.NGSINH.day == 29
            else teacher.NGSINH.day
        )
        if teacher.NGVL < earliest_start:
            raise InvalidInputError("Teacher must be at least 22 years old when hired !")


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


def _validate_department_head(
        db: Session,
        current_teacher: dict | None,
        teacher: TeacherCreate
) -> None:
    """ Hàm kiểm tra dữ liệu giáo viên. """
    if current_teacher and teacher_is_department_head(db, teacher.MAGV):
        if teacher.HOCVI not in {"TS", "PTS"} or teacher.MAKHOA != current_teacher["MAKHOA"]:
            raise InvalidInputError(
                "A department head must remain a TS/PTS teacher in the same department !"
            )


def create_teacher(db: Session, teacher: TeacherCreate) -> None:
    """ Hàm tạo dữ liệu giáo viên mới. """
    if get_teacher_from_repo(db, teacher.MAGV) is not None:
        raise DuplicateResourceError("Teacher already exists !")
    _validate_teacher(teacher)
    _validate_department(db, teacher)
    if teacher_salary_conflicts(db, teacher):
        raise InvalidInputError(
            "Teachers with the same degree, academic title and coefficient must have equal salary !"
        )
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
    _validate_department_head(db, current_teacher, teacher)
    if (
        teacher.MAKHOA != current_teacher["MAKHOA"]
        and teacher_has_assignments_outside_department(db, teacher.MAGV, teacher.MAKHOA)
    ):
        raise ResourceConflictError(
            "Teacher department cannot change while assignments belong to another department !"
        )
    if teacher_salary_conflicts(db, teacher):
        raise InvalidInputError(
            "Teachers with the same degree, academic title and coefficient must have equal salary !"
        )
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
    if teacher_is_department_head(db, teacher_id) or teacher_has_assignments(db, teacher_id):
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
