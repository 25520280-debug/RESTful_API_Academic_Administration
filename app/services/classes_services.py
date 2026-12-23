from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.classes_repositories import (
    class_has_students,
    class_has_teaching_assignments,
    count_all_classes,
    create_class_from_repo,
    delete_class_from_repo,
    get_class_from_repo,
    get_classes_from_repo,
    search_classes_from_repo,
    student_belongs_to_class,
    teacher_exists,
    update_class_from_repo
)
from app.schemas.classes_schemas import ClassCreate
from app.services.general_services import build_paginated_response


def get_all_classes(db: Session, skip: int = 0, limit: int = 10) -> dict:
    """ Hàm kiểm tra danh sách lớp học. """
    return build_paginated_response(
        count_all_classes(db),
        skip,
        limit,
        get_classes_from_repo(db, skip, limit),
        "classes"
    )


def get_class_by_id(db: Session, class_id: str) -> dict:
    """ Hàm truy xuất lớp học. """
    result = get_class_from_repo(db, class_id)
    if result is None:
        raise ResourceNotFoundError("Class not found !")
    return result


def search_classes(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất lớp học. """
    keyword = keyword.strip()
    if not keyword:
        raise InvalidInputError("Invalid search keyword !")
    return search_classes_from_repo(db, keyword)


def create_class(db: Session, class_data: ClassCreate) -> None:
    """ Hàm tạo dữ liệu lớp học mới. """
    if get_class_from_repo(db, class_data.MALOP) is not None:
        raise DuplicateResourceError("Class already exists !")
    if class_data.TRGLOP is not None:
        raise InvalidInputError(
            "Create the class without a class leader; assign one after adding its students."
        )
    if class_data.MAGVCN and not teacher_exists(db, class_data.MAGVCN):
        raise ResourceNotFoundError("Teacher not found !")

    try:
        create_class_from_repo(db, class_data)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Class violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def update_class(db: Session, class_data: ClassCreate) -> None:
    """ Hàm cập nhật dữ liệu lớp học. """
    current_class = get_class_from_repo(db, class_data.MALOP)
    if current_class is None:
        raise ResourceNotFoundError("Class not found !")
    if class_data.MAGVCN and not teacher_exists(db, class_data.MAGVCN):
        raise ResourceNotFoundError("Teacher not found !")
    if class_data.TRGLOP and not student_belongs_to_class(
        db, class_data.TRGLOP, class_data.MALOP
    ):
        raise InvalidInputError("Class leader must be a student in this class !")

    try:
        affected_rows = update_class_from_repo(db, class_data)
        if affected_rows == 0:
            raise ResourceNotFoundError("Class not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Class violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def delete_class(db: Session, class_id: str) -> None:
    """ Hàm xóa dữ liệu lớp học. """
    if get_class_from_repo(db, class_id) is None:
        raise ResourceNotFoundError("Class not found !")
    if class_has_students(db, class_id) or class_has_teaching_assignments(db, class_id):
        raise ResourceConflictError("Cannot delete a class with dependent records !")

    try:
        affected_rows = delete_class_from_repo(db, class_id)
        if affected_rows == 0:
            raise ResourceNotFoundError("Class not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Class is referenced by other records !") from error
    except Exception:
        db.rollback()
        raise
