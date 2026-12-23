from sqlalchemy import text
from sqlalchemy.orm import Session


def get_overview_from_repo(db: Session) -> dict:
    """ Hàm truy xuất thống kê trong database. """
    row = db.execute(
        text(
            """
            SELECT
                (SELECT COUNT(*) FROM HOCVIEN) AS students,
                (SELECT COUNT(*) FROM LOP) AS classes,
                (SELECT COUNT(*) FROM GIAOVIEN) AS teachers,
                (SELECT COUNT(*) FROM MONHOC) AS subjects
            """
        )
    ).fetchone()
    return dict(row._mapping)


def get_students_by_class_from_repo(db: Session) -> list[dict]:
    """ Hàm truy xuất thống kê trong database. """
    result = db.execute(
        text(
            """
            SELECT l.MALOP, l.TENLOP, COUNT(h.MAHV) AS SISO
            FROM LOP l
            LEFT JOIN HOCVIEN h ON h.MALOP = l.MALOP
            GROUP BY l.MALOP, l.TENLOP
            ORDER BY l.MALOP
            """
        )
    )
    return [dict(row._mapping) for row in result.fetchall()]


def get_exam_result_statistics_from_repo(
        db: Session,
        student_id: str | None,
        subject_id: str | None,
        attempt: int | None,
        min_score: float | None,
        max_score: float | None
) -> dict:
    """ Hàm truy xuất thống kê trong database. """
    clauses = []
    params = {}
    for column, key, value in (
        ("MAHV", "student_id", student_id),
        ("MAMH", "subject_id", subject_id),
        ("LANTHI", "attempt", attempt),
        ("DIEM", "min_score", min_score),
        ("DIEM", "max_score", max_score)
    ):
        if value is not None:
            operator = ">=" if key == "min_score" else "<=" if key == "max_score" else "="
            clauses.append(f"{column} {operator} :{key}")
            params[key] = value
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    row = db.execute(
        text(
            f"""
            SELECT COUNT(*) AS total_results,
                   SUM(CASE WHEN KQUA = N'Đạt' THEN 1 ELSE 0 END) AS passed,
                   SUM(CASE WHEN KQUA = N'Không đạt' THEN 1 ELSE 0 END) AS failed,
                   AVG(CAST(DIEM AS float)) AS average_score
            FROM KETQUATHI
            {where}
            """
        ),
        params
    ).fetchone()
    values = dict(row._mapping)
    return {
        "total_results": values["total_results"] or 0,
        "passed": values["passed"] or 0,
        "failed": values["failed"] or 0,
        "average_score": values["average_score"]
    }


def get_average_scores_from_repo(
        db: Session,
        subject_id: str | None,
        class_id: str | None
) -> list[dict]:
    """ Hàm truy xuất thống kê trong database. """
    clauses = []
    params = {}
    if subject_id is not None:
        clauses.append("mh.MAMH = :subject_id")
        params["subject_id"] = subject_id
    if class_id is not None:
        clauses.append("hv.MALOP = :class_id")
        params["class_id"] = class_id
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    result = db.execute(
        text(
            f"""
            SELECT mh.MAMH, mh.TENMH,
                   AVG(CAST(kq.DIEM AS float)) AS average_score,
                   COUNT(kq.MAHV) AS total_results
            FROM MONHOC mh
            LEFT JOIN KETQUATHI kq ON kq.MAMH = mh.MAMH
            LEFT JOIN HOCVIEN hv ON hv.MAHV = kq.MAHV
            {where}
            GROUP BY mh.MAMH, mh.TENMH
            ORDER BY mh.MAMH
            """
        ),
        params
    )
    return [dict(row._mapping) for row in result.fetchall()]
