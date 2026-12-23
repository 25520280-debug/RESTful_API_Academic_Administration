from datetime import date

from sqlalchemy import exc
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateResourceError,
    InvalidInputError,
    ResourceConflictError,
    ResourceNotFoundError
)
from app.repositories.teaching_assignments_repositories import (
    assignment_has_exam_results,
    class_exists,
    count_assignments_from_repo,
    count_class_semester_subjects,
    create_assignment_from_repo,
    delete_assignment_from_repo,
    get_assignment_from_repo,
    get_assignments_from_repo,
    get_dependents_without_valid_prerequisite_after_schedule_change,
    get_prerequisite_subjects_without_valid_schedule,
    subject_exists,
    teacher_can_teach_subject,
    teacher_exists,
    update_assignment_from_repo
)
from app.schemas.teaching_assignments_schemas import TeachingAssignmentCreate
from app.services.general_services import build_paginated_response


def get_all_assignments(
        db: Session,
        skip: int = 0,
        limit: int = 10,
        teacher_id: str | None = None,
        class_id: str | None = None,
        subject_id: str | None = None,
        semester: int | None = None,
        year: int | None = None
) -> dict:
    """ Hàm kiểm tra danh sách phân công giảng dạy. """
    filters = (teacher_id, class_id, subject_id, semester, year)
    return build_paginated_response(
        count_assignments_from_repo(db, *filters),
        skip,
        limit,
        get_assignments_from_repo(db, skip, limit, *filters),
        "teaching_assignments"
    )


def get_assignment_by_id(db: Session, class_id: str, subject_id: str) -> dict:
    """ Hàm truy xuất phân công giảng dạy. """
    assignment = get_assignment_from_repo(db, class_id, subject_id)
    if assignment is None:
        raise ResourceNotFoundError("Teaching assignment not found !")
    return assignment


def _validate_assignment(
        db: Session,
        assignment: TeachingAssignmentCreate,
        exclude_subject_id: str | None = None
) -> None:
    """ Hàm kiểm tra dữ liệu phân công giảng dạy. """
    if assignment.TUNGAY >= assignment.DENNGAY:
        raise InvalidInputError("Assignment start date must be before its end date !")
    if not class_exists(db, assignment.MALOP):
        raise ResourceNotFoundError("Class not found !")
    if not subject_exists(db, assignment.MAMH):
        raise ResourceNotFoundError("Subject not found !")
    invalid_prerequisites = get_prerequisite_subjects_without_valid_schedule(
        db,
        assignment.MALOP,
        assignment.MAMH,
        assignment.TUNGAY
    )
    if invalid_prerequisites:
        raise InvalidInputError(
            "Every prerequisite subject must be scheduled in the same class "
            "and end before this assignment starts !"
        )
    if assignment.MAGV is not None:
        if not teacher_exists(db, assignment.MAGV):
            raise ResourceNotFoundError("Teacher not found !")
        if not teacher_can_teach_subject(db, assignment.MAGV, assignment.MAMH):
            raise InvalidInputError("Teacher may only teach a subject in their department !")
    if count_class_semester_subjects(
        db,
        assignment.MALOP,
        assignment.HOCKY,
        assignment.NAM,
        exclude_subject_id
    ) >= 3:
        raise InvalidInputError("A class cannot study more than three subjects in a semester !")


def _validate_prerequisite_schedule_change(
        db: Session,
        class_id: str,
        prerequisite_subject_id: str,
        proposed_end_date: date | None = None,
        exclude_current_assignment: bool = False
) -> None:
    """Kiểm tra thay đổi lịch tiên quyết có làm mất lịch hợp lệ của môn phụ thuộc."""
    invalid_dependents = get_dependents_without_valid_prerequisite_after_schedule_change(
        db,
        class_id,
        prerequisite_subject_id,
        proposed_end_date,
        exclude_current_assignment
    )
    if invalid_dependents:
        raise ResourceConflictError(
            "Schedule change would invalidate a dependent teaching assignment !"
        )


def create_assignment(db: Session, assignment: TeachingAssignmentCreate) -> None:
    """ Hàm tạo dữ liệu phân công giảng dạy mới. """
    if get_assignment_from_repo(db, assignment.MALOP, assignment.MAMH) is not None:
        raise DuplicateResourceError("Teaching assignment already exists for this class and subject !")
    _validate_assignment(db, assignment)
    _validate_prerequisite_schedule_change(
        db,
        assignment.MALOP,
        assignment.MAMH,
        proposed_end_date=assignment.DENNGAY
    )
    try:
        create_assignment_from_repo(db, assignment)
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Teaching assignment violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def update_assignment(db: Session, assignment: TeachingAssignmentCreate) -> None:
    """ Hàm cập nhật dữ liệu phân công giảng dạy. """
    current_assignment = get_assignment_from_repo(db, assignment.MALOP, assignment.MAMH)
    if current_assignment is None:
        raise ResourceNotFoundError("Teaching assignment not found !")
    _validate_assignment(db, assignment, exclude_subject_id=assignment.MAMH)
    _validate_prerequisite_schedule_change(
        db,
        assignment.MALOP,
        assignment.MAMH,
        proposed_end_date=assignment.DENNGAY,
        exclude_current_assignment=True
    )
    try:
        affected_rows = update_assignment_from_repo(db, assignment)
        if affected_rows == 0:
            raise ResourceNotFoundError("Teaching assignment not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Teaching assignment violates a database constraint !") from error
    except Exception:
        db.rollback()
        raise


def delete_assignment(db: Session, class_id: str, subject_id: str) -> None:
    """ Hàm xóa dữ liệu phân công giảng dạy. """
    if get_assignment_from_repo(db, class_id, subject_id) is None:
        raise ResourceNotFoundError("Teaching assignment not found !")
    if assignment_has_exam_results(db, class_id, subject_id):
        raise ResourceConflictError("Cannot delete an assignment with exam results !")
    _validate_prerequisite_schedule_change(
        db,
        class_id,
        subject_id,
        exclude_current_assignment=True
    )
    try:
        affected_rows = delete_assignment_from_repo(db, class_id, subject_id)
        if affected_rows == 0:
            raise ResourceNotFoundError("Teaching assignment not found !")
        db.commit()
    except exc.IntegrityError as error:
        db.rollback()
        raise ResourceConflictError("Assignment is referenced by other records !") from error
    except Exception:
        db.rollback()
        raise
