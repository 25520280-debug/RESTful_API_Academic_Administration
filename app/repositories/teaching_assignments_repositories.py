from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories.general_repositories import build_where_clause
from app.schemas.teaching_assignments_schemas import TeachingAssignmentCreate


def get_assignments_from_repo(
        db: Session,
        skip: int,
        limit: int,
        teacher_id: str | None = None,
        class_id: str | None = None,
        subject_id: str | None = None,
        semester: int | None = None,
        year: int | None = None
) -> list[dict]:
    """ Hàm truy xuất phân công giảng dạy trong database. """
    where, params = build_where_clause((
        ("MAGV", "teacher_id", teacher_id, "="),
        ("MALOP", "class_id", class_id, "="),
        ("MAMH", "subject_id", subject_id, "="),
        ("HOCKY", "semester", semester, "="),
        ("NAM", "year", year, "=")
    ))
    params.update({"skip": skip, "limit": limit})
    result = db.execute(
        text(
            f"""
            SELECT MALOP, MAMH, MAGV, HOCKY, NAM, TUNGAY, DENNGAY
            FROM GIANGDAY
            {where}
            ORDER BY NAM, HOCKY, MALOP, MAMH
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        params
    )
    return [dict(row._mapping) for row in result.fetchall()]


def count_assignments_from_repo(
        db: Session,
        teacher_id: str | None = None,
        class_id: str | None = None,
        subject_id: str | None = None,
        semester: int | None = None,
        year: int | None = None
) -> int:
    """ Hàm đếm phân công giảng dạy trong database. """
    where, params = build_where_clause((
        ("MAGV", "teacher_id", teacher_id, "="),
        ("MALOP", "class_id", class_id, "="),
        ("MAMH", "subject_id", subject_id, "="),
        ("HOCKY", "semester", semester, "="),
        ("NAM", "year", year, "=")
    ))
    return db.execute(text(f"SELECT COUNT(*) FROM GIANGDAY{where}"), params).scalar()


def get_assignment_from_repo(db: Session, class_id: str, subject_id: str) -> dict | None:
    """ Hàm truy xuất phân công giảng dạy trong database. """
    row = db.execute(
        text(
            """
            SELECT MALOP, MAMH, MAGV, HOCKY, NAM, TUNGAY, DENNGAY
            FROM GIANGDAY WHERE MALOP = :class_id AND MAMH = :subject_id
            """
        ),
        {"class_id": class_id, "subject_id": subject_id}
    ).fetchone()
    return dict(row._mapping) if row is not None else None


def get_prerequisite_subjects_without_valid_schedule(
        db: Session,
        class_id: str,
        subject_id: str,
        start_date: date
) -> list[str]:
    """Truy xuất môn tiên quyết chưa có lịch kết thúc trước trong cùng lớp."""
    result = db.execute(
        text(
            """
            SELECT dk.MAMH_TRUOC
            FROM DIEUKIEN AS dk
            WHERE dk.MAMH = :subject_id
              AND NOT EXISTS (
                  SELECT 1
                  FROM GIANGDAY AS p
                  WHERE p.MALOP = :class_id
                    AND p.MAMH = dk.MAMH_TRUOC
                    AND p.DENNGAY < :start_date
              )
            ORDER BY dk.MAMH_TRUOC
            """
        ),
        {
            "class_id": class_id,
            "subject_id": subject_id,
            "start_date": start_date
        }
    )
    return [row._mapping["MAMH_TRUOC"] for row in result.fetchall()]


def get_dependents_without_valid_prerequisite_after_schedule_change(
        db: Session,
        class_id: str,
        prerequisite_subject_id: str,
        proposed_end_date: date | None = None,
        exclude_current_assignment: bool = False
) -> list[dict]:
    """Truy xuất phân công phụ thuộc bị mất lịch tiên quyết hợp lệ sau thay đổi."""
    proposed_schedule_clause = ""
    params = {
        "class_id": class_id,
        "prerequisite_subject_id": prerequisite_subject_id
    }
    if proposed_end_date is not None:
        proposed_schedule_clause = "OR :proposed_end_date < d.TUNGAY"
        params["proposed_end_date"] = proposed_end_date

    excluded_assignment_clause = ""
    if exclude_current_assignment:
        excluded_assignment_clause = """
                    AND NOT (
                        p.MALOP = :class_id
                        AND p.MAMH = :prerequisite_subject_id
                    )
        """

    result = db.execute(
        text(
            f"""
            SELECT DISTINCT d.MALOP, d.MAMH
            FROM DIEUKIEN AS dk
            JOIN GIANGDAY AS d ON d.MAMH = dk.MAMH
            WHERE d.MALOP = :class_id
              AND dk.MAMH_TRUOC = :prerequisite_subject_id
              AND NOT (
                  EXISTS (
                      SELECT 1
                      FROM GIANGDAY AS p
                      WHERE p.MALOP = d.MALOP
                        AND p.MAMH = dk.MAMH_TRUOC
                        AND p.DENNGAY < d.TUNGAY
                        {excluded_assignment_clause}
                  )
                  {proposed_schedule_clause}
              )
            ORDER BY d.MAMH
            """
        ),
        params
    )
    return [dict(row._mapping) for row in result.fetchall()]


def class_exists(db: Session, class_id: str) -> bool:
    """ Hàm kiểm tra phân công giảng dạy trong database. """
    return db.execute(text("SELECT 1 FROM LOP WHERE MALOP = :id"), {"id": class_id}).scalar() is not None


def subject_exists(db: Session, subject_id: str) -> bool:
    """ Hàm kiểm tra phân công giảng dạy trong database. """
    return db.execute(text("SELECT 1 FROM MONHOC WHERE MAMH = :id"), {"id": subject_id}).scalar() is not None


def teacher_exists(db: Session, teacher_id: str) -> bool:
    """ Hàm kiểm tra phân công giảng dạy trong database. """
    return db.execute(text("SELECT 1 FROM GIAOVIEN WHERE MAGV = :id"), {"id": teacher_id}).scalar() is not None


def teacher_can_teach_subject(db: Session, teacher_id: str, subject_id: str) -> bool:
    """ Hàm kiểm tra phân công giảng dạy trong database. """
    result = db.execute(
        text(
            """
            SELECT 1
            FROM GIAOVIEN gv
            JOIN MONHOC mh ON mh.MAKHOA = gv.MAKHOA
            WHERE gv.MAGV = :teacher_id AND mh.MAMH = :subject_id
            """
        ),
        {"teacher_id": teacher_id, "subject_id": subject_id}
    )
    return result.scalar() is not None


def count_class_semester_subjects(
        db: Session,
        class_id: str,
        semester: int,
        year: int,
        exclude_subject_id: str | None = None
) -> int:
    """ Hàm đếm phân công giảng dạy trong database. """
    exclude_clause = ""
    params = {
        "class_id": class_id,
        "semester": semester,
        "year": year
    }
    if exclude_subject_id is not None:
        exclude_clause = " AND MAMH <> :exclude_subject_id"
        params["exclude_subject_id"] = exclude_subject_id
    result = db.execute(
        text(
            f"""
            SELECT COUNT(*) FROM GIANGDAY
            WHERE MALOP = :class_id AND HOCKY = :semester AND NAM = :year
            {exclude_clause}
            """
        ),
        params
    )
    return result.scalar()


def assignment_has_exam_results(db: Session, class_id: str, subject_id: str) -> bool:
    """ Hàm kiểm tra phân công giảng dạy trong database. """
    result = db.execute(
        text(
            """
            SELECT 1
            FROM HOCVIEN hv
            JOIN KETQUATHI kq ON kq.MAHV = hv.MAHV
            WHERE hv.MALOP = :class_id AND kq.MAMH = :subject_id
            """
        ),
        {"class_id": class_id, "subject_id": subject_id}
    )
    return result.scalar() is not None


def create_assignment_from_repo(db: Session, assignment: TeachingAssignmentCreate) -> None:
    """ Hàm thêm phân công giảng dạy vào database. """
    db.execute(
        text(
            """
            INSERT INTO GIANGDAY
                (MALOP, MAMH, MAGV, HOCKY, NAM, TUNGAY, DENNGAY)
            VALUES
                (:MALOP, :MAMH, :MAGV, :HOCKY, :NAM, :TUNGAY, :DENNGAY)
            """
        ),
        assignment.model_dump()
    )


def update_assignment_from_repo(db: Session, assignment: TeachingAssignmentCreate) -> int:
    """ Hàm cập nhật phân công giảng dạy trong database. """
    result = db.execute(
        text(
            """
            UPDATE GIANGDAY
            SET MAGV = :MAGV, HOCKY = :HOCKY, NAM = :NAM,
                TUNGAY = :TUNGAY, DENNGAY = :DENNGAY
            WHERE MALOP = :MALOP AND MAMH = :MAMH
            """
        ),
        assignment.model_dump()
    )
    return result.rowcount


def delete_assignment_from_repo(db: Session, class_id: str, subject_id: str) -> int:
    """ Hàm xóa phân công giảng dạy khỏi database. """
    result = db.execute(
        text("DELETE FROM GIANGDAY WHERE MALOP = :class_id AND MAMH = :subject_id"),
        {"class_id": class_id, "subject_id": subject_id}
    )
    return result.rowcount
