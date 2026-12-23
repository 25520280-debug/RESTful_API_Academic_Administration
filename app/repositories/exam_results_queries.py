from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories.general_repositories import build_where_clause
from app.schemas.exam_results_schemas import ExamResultCreate, ExamResultUpdate


def student_exists_from_repo(db: Session, student_id: str) -> bool:
    """Kiểm tra học viên có tồn tại hay không."""
    return db.execute(
        text("SELECT 1 FROM HOCVIEN WHERE MAHV = :student_id"),
        {"student_id": student_id}
    ).scalar() is not None


def subject_exists_from_repo(db: Session, subject_id: str) -> bool:
    """Kiểm tra môn học có tồn tại hay không."""
    return db.execute(
        text("SELECT 1 FROM MONHOC WHERE MAMH = :subject_id"),
        {"subject_id": subject_id}
    ).scalar() is not None


def get_exam_attempts_from_repo(
        db: Session,
        student_id: str,
        subject_id: str
) -> list[dict]:
    """Lấy các lần thi đã có của học viên theo môn học."""
    result = db.execute(
        text(
            """
            SELECT LANTHI, NGTHI, DIEM
            FROM KETQUATHI
            WHERE MAHV = :student_id AND MAMH = :subject_id
            ORDER BY LANTHI
            """
        ),
        {"student_id": student_id, "subject_id": subject_id}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def subject_completed_before_exam_from_repo(
        db: Session,
        student_id: str,
        subject_id: str,
        exam_date: date
) -> bool:
    """Kiểm tra lớp học viên đã kết thúc môn trước ngày thi."""
    return bool(
        db.execute(
            text(
                """
                SELECT CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM HOCVIEN AS hv
                        JOIN GIANGDAY AS gd ON gd.MALOP = hv.MALOP
                        WHERE hv.MAHV = :student_id
                          AND gd.MAMH = :subject_id
                          AND gd.DENNGAY < :exam_date
                    )
                    THEN 1
                    ELSE 0
                END
                """
            ),
            {
                "student_id": student_id,
                "subject_id": subject_id,
                "exam_date": exam_date
            }
        ).scalar()
    )


def create_exam_result_from_repo(
        db: Session,
        exam_result: ExamResultCreate
) -> int:
    """Thêm kết quả thi, không ghi vào cột tính toán KQUA."""
    result = db.execute(
        text(
            """
            INSERT INTO KETQUATHI (MAHV, MAMH, LANTHI, NGTHI, DIEM)
            VALUES (:student_id, :subject_id, :attempt, :exam_date, :score)
            """
        ),
        {
            "student_id": exam_result.MAHV,
            "subject_id": exam_result.MAMH,
            "attempt": exam_result.LANTHI,
            "exam_date": exam_result.NGTHI,
            "score": exam_result.DIEM
        }
    )
    return result.rowcount


def update_exam_result_from_repo(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int,
        exam_result: ExamResultUpdate
) -> int:
    """Cập nhật ngày thi và điểm của một kết quả."""
    result = db.execute(
        text(
            """
            UPDATE KETQUATHI
            SET NGTHI = :exam_date, DIEM = :score
            WHERE MAHV = :student_id
              AND MAMH = :subject_id
              AND LANTHI = :attempt
            """
        ),
        {
            "student_id": student_id,
            "subject_id": subject_id,
            "attempt": attempt,
            "exam_date": exam_result.NGTHI,
            "score": exam_result.DIEM
        }
    )
    return result.rowcount


def delete_exam_result_from_repo(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int
) -> int:
    """Xóa một kết quả thi."""
    result = db.execute(
        text(
            """
            DELETE FROM KETQUATHI
            WHERE MAHV = :student_id
              AND MAMH = :subject_id
              AND LANTHI = :attempt
            """
        ),
        {"student_id": student_id, "subject_id": subject_id, "attempt": attempt}
    )
    return result.rowcount


def refresh_student_exam_summary_from_repo(db: Session, student_id: str) -> int:
    """Tính lại điểm trung bình, xếp loại và ghi chú của học viên."""
    result = db.execute(
        text(
            """
            UPDATE hv
            SET DIEMTB = latest_scores.DIEMTB,
                XEPLOAI = CASE
                    WHEN latest_scores.DIEMTB IS NULL THEN NULL
                    WHEN latest_scores.DIEMTB >= 9 THEN 'XS'
                    WHEN latest_scores.DIEMTB >= 8 THEN 'G'
                    WHEN latest_scores.DIEMTB >= 6.5 THEN 'K'
                    WHEN latest_scores.DIEMTB >= 5 THEN 'TB'
                    ELSE 'Y'
                END,
                GHICHU = CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM KETQUATHI AS failed_third_attempt
                        WHERE failed_third_attempt.MAHV = :student_id
                          AND failed_third_attempt.LANTHI = 3
                          AND failed_third_attempt.DIEM < 5
                    ) THEN N'Cấm thi'
                    ELSE NULL
                END
            FROM HOCVIEN AS hv
            OUTER APPLY (
                SELECT AVG(CAST(latest_attempts.DIEM AS decimal(10,2))) AS DIEMTB
                FROM (
                    SELECT DIEM,
                           ROW_NUMBER() OVER (
                               PARTITION BY MAMH
                               ORDER BY LANTHI DESC
                           ) AS attempt_rank
                    FROM KETQUATHI
                    WHERE MAHV = :student_id
                ) AS latest_attempts
                WHERE latest_attempts.attempt_rank = 1
            ) AS latest_scores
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
        attempt: int | None = None,
        outcome: str | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> list[dict]:
    """ Hàm truy xuất kết quả thi trong database. """
    where, params = build_where_clause((
        ("MAHV", "student_id", student_id, "="),
        ("MAMH", "subject_id", subject_id, "="),
        ("LANTHI", "attempt", attempt, "="),
        ("KQUA", "outcome", outcome, "="),
        ("DIEM", "min_score", min_score, ">="),
        ("DIEM", "max_score", max_score, "<=")
    ))
    params.update({"skip": skip, "limit": limit})
    result = db.execute(
        text(
            f"""
            SELECT MAHV, MAMH, LANTHI, NGTHI, DIEM, KQUA
            FROM KETQUATHI
            {where}
            ORDER BY MAHV, MAMH, LANTHI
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
        attempt: int | None = None,
        outcome: str | None = None,
        min_score: float | None = None,
        max_score: float | None = None
) -> int:
    """ Hàm đếm kết quả thi trong database. """
    where, params = build_where_clause((
        ("MAHV", "student_id", student_id, "="),
        ("MAMH", "subject_id", subject_id, "="),
        ("LANTHI", "attempt", attempt, "="),
        ("KQUA", "outcome", outcome, "="),
        ("DIEM", "min_score", min_score, ">="),
        ("DIEM", "max_score", max_score, "<=")
    ))
    return db.execute(text(f"SELECT COUNT(*) FROM KETQUATHI{where}"), params).scalar()


def get_exam_result_from_repo(
        db: Session,
        student_id: str,
        subject_id: str,
        attempt: int
) -> dict | None:
    """ Hàm truy xuất kết quả thi trong database. """
    row = db.execute(
        text(
            """
            SELECT MAHV, MAMH, LANTHI, NGTHI, DIEM, KQUA
            FROM KETQUATHI
            WHERE MAHV = :student_id AND MAMH = :subject_id AND LANTHI = :attempt
            """
        ),
        {"student_id": student_id, "subject_id": subject_id, "attempt": attempt}
    ).fetchone()
    return dict(row._mapping) if row is not None else None
