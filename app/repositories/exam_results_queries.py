from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories.general_repositories import build_where_clause
from app.schemas.exam_results_schemas import ExamResultCreate, ExamResultUpdate


def student_exists_from_repo(db: Session, student_id: str) -> bool:
    return db.execute(
        text("SELECT 1 FROM HOCVIEN WHERE MAHV = :student_id"),
        {"student_id": student_id}
    ).scalar() is not None


def subject_exists_from_repo(db: Session, subject_id: str) -> bool:
    return db.execute(
        text("SELECT 1 FROM MONHOC WHERE MAMH = :subject_id"),
        {"subject_id": subject_id}
    ).scalar() is not None


def create_exam_result_from_repo(db: Session, exam_result: ExamResultCreate) -> int:
    result = db.execute(
        text(
            """
            INSERT INTO KETQUATHI (MAHV, MAMH, NGTHI, DIEM)
            VALUES (:student_id, :subject_id, :exam_date, :score)
            """
        ),
        {
            "student_id": exam_result.MAHV,
            "subject_id": exam_result.MAMH,
            "exam_date": exam_result.NGTHI,
            "score": exam_result.DIEM
        }
    )
    return result.rowcount


def update_exam_result_from_repo(
        db: Session,
        student_id: str,
        subject_id: str,
        exam_result: ExamResultUpdate
) -> int:
    result = db.execute(
        text(
            """
            UPDATE KETQUATHI
            SET NGTHI = :exam_date, DIEM = :score
            WHERE MAHV = :student_id AND MAMH = :subject_id
            """
        ),
        {
            "student_id": student_id,
            "subject_id": subject_id,
            "exam_date": exam_result.NGTHI,
            "score": exam_result.DIEM
        }
    )
    return result.rowcount


def delete_exam_result_from_repo(
        db: Session,
        student_id: str,
        subject_id: str
) -> int:
    result = db.execute(
        text("DELETE FROM KETQUATHI WHERE MAHV = :student_id AND MAMH = :subject_id"),
        {"student_id": student_id, "subject_id": subject_id}
    )
    return result.rowcount


def refresh_student_exam_summary_from_repo(db: Session, student_id: str) -> int:
    result = db.execute(
        text(
            """
            UPDATE hv
            SET DIEMTB = scores.DIEMTB,
                XEPLOAI = CASE
                    WHEN scores.DIEMTB IS NULL THEN NULL
                    WHEN scores.DIEMTB >= 9 THEN 'XS'
                    WHEN scores.DIEMTB >= 8 THEN 'G'
                    WHEN scores.DIEMTB >= 6.5 THEN 'K'
                    WHEN scores.DIEMTB >= 5 THEN 'TB'
                    ELSE 'Y'
                END,
                GHICHU = NULL
            FROM HOCVIEN AS hv
            OUTER APPLY (
                SELECT CAST(ROUND(AVG(CAST(DIEM AS decimal(10, 2))), 2) AS numeric(4, 2)) AS DIEMTB
                FROM KETQUATHI
                WHERE MAHV = :student_id
            ) AS scores
            WHERE hv.MAHV = :student_id
            """
        ),
        {"student_id": student_id}
    )
    return result.rowcount


def get_exam_results_from_repo(
        db: Session,
        skip: int,
        limit: int,
        student_id: str | None = None,
        subject_id: str | None = None,
        outcome: str | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> list[dict]:
    where, params = build_where_clause((
        ("MAHV", "student_id", student_id, "="),
        ("MAMH", "subject_id", subject_id, "="),
        ("KQUA", "outcome", outcome, "="),
        ("DIEM", "min_score", min_score, ">="),
        ("DIEM", "max_score", max_score, "<=")
    ))
    params.update({"skip": skip, "limit": limit})
    result = db.execute(
        text(
            f"""
            SELECT MAHV, MAMH, NGTHI, DIEM, KQUA
            FROM KETQUATHI
            {where}
            ORDER BY MAHV, MAMH
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        params
    )
    return [dict(row._mapping) for row in result.fetchall()]


def count_exam_results_from_repo(
        db: Session,
        student_id: str | None = None,
        subject_id: str | None = None,
        outcome: str | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> int:
    where, params = build_where_clause((
        ("MAHV", "student_id", student_id, "="),
        ("MAMH", "subject_id", subject_id, "="),
        ("KQUA", "outcome", outcome, "="),
        ("DIEM", "min_score", min_score, ">="),
        ("DIEM", "max_score", max_score, "<=")
    ))
    return db.execute(text(f"SELECT COUNT(*) FROM KETQUATHI{where}"), params).scalar()


def get_exam_result_from_repo(
        db: Session,
        student_id: str,
        subject_id: str
) -> dict | None:
    row = db.execute(
        text(
            """
            SELECT MAHV, MAMH, NGTHI, DIEM, KQUA
            FROM KETQUATHI
            WHERE MAHV = :student_id AND MAMH = :subject_id
            """
        ),
        {"student_id": student_id, "subject_id": subject_id}
    ).fetchone()
    return dict(row._mapping) if row is not None else None
