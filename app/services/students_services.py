from datetime import date

from sqlalchemy.orm import Session
from app.core.exceptions import (
    ResourceNotFoundError,
    InvalidInputError,
    DuplicateResourceError,
    ResourceConflictError
)
from app.repositories.classes_repositories import (
    clear_class_leader_from_repo,
    get_class_from_repo,
    sync_class_size_from_repo
)
from app.repositories.students_repositories import (
    get_students_from_repo,
    get_student_from_repo,
    search_students_from_repo,
    count_all_students,
    create_student_from_repo,
    update_student_from_repo,
    delete_student_from_repo
)
from app.schemas.students_schemas import (
    StudentCreate
)
from app.services.general_services import build_paginated_response
from app.repositories.exam_results_repositories import has_students_exam


def _validate_student_age(stud: StudentCreate) -> None:
    """ Ensure a student is at least 18 years old. """
    today = date.today()
    age = today.year - stud.NGSINH.year - (
        (today.month, today.day) < (stud.NGSINH.month, stud.NGSINH.day)
    )
    if age < 18:
        raise InvalidInputError("Student must be at least 18 years old !")


def get_all_students(
        db: Session,
        skip: int = 0,
        limit: int = 100
) -> dict:
    """ Hàm kiểm tra danh sách học viên. """
    total = count_all_students(db)
    students = get_students_from_repo(db, skip, limit)

    return build_paginated_response(total, skip, limit, students, "students")

def get_student_by_id(
        db : Session,
        student_id : str,
) -> dict :
    """ Hàm kiểm tra ID học viên có tồn tại hay không. """
    result = get_student_from_repo(db, student_id)

    if result is None:
        raise ResourceNotFoundError("Student not found !")
    return result

def search_students_by_name(
        db : Session,
        name: str
):
    """ Hàm kiểm tra họ tên học viên. """
    name = name.strip()

    if not name:
        raise InvalidInputError("Invalid name !")

    result = search_students_from_repo(db, name)

    return result

def create_student(
        db : Session,
        stud : StudentCreate
):
    """ Hàm tạo dữ liệu học viên mới. """
    _validate_student_age(stud)

    if get_student_from_repo(db, stud.MAHV) is not None:
        raise DuplicateResourceError("Student already exists !")
    if get_class_from_repo(db, stud.MALOP) is None:
        raise ResourceNotFoundError("Class not found !")

    try :
        create_student_from_repo(db, stud)
        sync_class_size_from_repo(db, stud.MALOP)
        db.commit()

    except Exception :
        db.rollback()
        raise

# Hàm bổ trợ cho update.
def is_student_unchanged(
        current_student: dict,
        new_student: StudentCreate
):
    """ Hàm kiểm tra dữ liệu giống nhau. """
    return (
        current_student["HO"] == new_student.HO
        and current_student["TEN"] == new_student.TEN
        and current_student["NGSINH"] == new_student.NGSINH
        and current_student["GIOITINH"] == new_student.GIOITINH
        and current_student["MALOP"] == new_student.MALOP
    )

def update_student(
        db : Session,
        stud : StudentCreate
):
    """ Hàm cập nhật toàn phần dữ liệu học viên. """
    _validate_student_age(stud)

    current_student = get_student_from_repo(db, stud.MAHV)

    if current_student is None:
        raise ResourceNotFoundError("Student not found !")
    if is_student_unchanged(current_student, stud):
        return None
    if get_class_from_repo(db, stud.MALOP) is None:
        raise ResourceNotFoundError("Class not found !")

    try :
        affected_rows = update_student_from_repo(db, stud)

        if affected_rows == 0 :
            raise ResourceNotFoundError("Student not found !")

        sync_class_size_from_repo(db, current_student["MALOP"])
        sync_class_size_from_repo(db, stud.MALOP)
        db.commit()
    except Exception :
        db.rollback()
        raise

def delete_student(
        db : Session,
        stud_id : str
):
    """ Hàm xóa dữ liệu học viên. """
    student = get_student_from_repo(db, stud_id)
    if student is None:
        raise ResourceNotFoundError("Student not found !")
    if has_students_exam(db, stud_id):
        raise ResourceConflictError("Cannot delete student !")

    try :
        clear_class_leader_from_repo(db, stud_id)
        affected_rows = delete_student_from_repo(db, stud_id)

        if affected_rows == 0:
            raise ResourceNotFoundError("Student not found !")

        sync_class_size_from_repo(db, student["MALOP"])
        db.commit()

    except Exception :
        db.rollback()
        raise