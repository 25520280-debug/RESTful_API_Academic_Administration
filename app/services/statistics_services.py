from sqlalchemy.orm import Session

from app.core.exceptions import InvalidInputError
from app.repositories.statistics_repositories import (
    get_average_scores_from_repo,
    get_exam_result_statistics_from_repo,
    get_overview_from_repo,
    get_students_by_class_from_repo
)


def get_overview(db: Session) -> dict:
    """ Hàm truy xuất thống kê. """
    return get_overview_from_repo(db)


def get_students_by_class(db: Session) -> list[dict]:
    """ Hàm truy xuất thống kê. """
    return get_students_by_class_from_repo(db)


def get_exam_result_statistics(
        db: Session,
        student_id: str | None = None,
        subject_id: str | None = None,
        attempt: int | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> dict:
    """ Hàm truy xuất thống kê. """
    if min_score is not None and max_score is not None and min_score > max_score:
        raise InvalidInputError("Minimum score cannot exceed maximum score !")
    return get_exam_result_statistics_from_repo(
        db, student_id, subject_id, attempt, min_score, max_score
    )


def get_average_scores(
        db: Session,
        subject_id: str | None = None,
        class_id: str | None = None
) -> list[dict]:
    """ Hàm truy xuất thống kê. """
    return get_average_scores_from_repo(db, subject_id, class_id)
