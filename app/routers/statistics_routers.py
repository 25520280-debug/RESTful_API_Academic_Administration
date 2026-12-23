from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_statistics_view
from app.core.exceptions import InvalidInputError
from app.database import get_db
from app.routers.general_routers import http_exception_for_error
from app.schemas.statistics_schemas import (
    AverageScoreItem,
    ExamResultStatistics,
    StatisticsOverview,
    StudentsByClassItem
)
from app.services.statistics_services import (
    get_average_scores,
    get_exam_result_statistics,
    get_overview,
    get_students_by_class
)

router = APIRouter()


@router.get(
    "/overview",
    response_model=StatisticsOverview,
    dependencies=[Depends(require_statistics_view)]
)
def overview(db: Session = Depends(get_db)):
    """ Endpoint truy xuất thông tin tổng quan. """
    return get_overview(db)


@router.get(
    "/students-by-class",
    response_model=list[StudentsByClassItem],
    dependencies=[Depends(require_statistics_view)]
)
def students_by_class(db: Session = Depends(get_db)):
    """ Endpoint truy xuất thống kê thống kê theo lớp. """
    return get_students_by_class(db)


@router.get(
    "/exam-results",
    response_model=ExamResultStatistics,
    dependencies=[Depends(require_statistics_view)]
)
def exam_result_statistics(
        db: Session = Depends(get_db),
        mahv: str | None = Query(default=None, max_length=5),
        mamh: str | None = Query(default=None, max_length=10),
        lanthi: int | None = Query(default=None, ge=1, le=3),
        diem_tu: float | None = Query(default=None, ge=0, le=10),
        diem_den: float | None = Query(default=None, ge=0, le=10)
):
    """ Endpoint xử lý thống kê. """
    try:
        return get_exam_result_statistics(db, mahv, mamh, lanthi, diem_tu, diem_den)
    except InvalidInputError as error:
        raise http_exception_for_error(error) from error


@router.get(
    "/average-scores",
    response_model=list[AverageScoreItem],
    dependencies=[Depends(require_statistics_view)]
)
def average_scores(
        db: Session = Depends(get_db),
        mamh: str | None = Query(default=None, max_length=10),
        malop: str | None = Query(default=None, max_length=3)
):
    """ Endpoint truy xuất thống kê. """
    return get_average_scores(db, mamh, malop)
