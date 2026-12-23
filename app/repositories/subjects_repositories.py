from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.subjects_schemas import SubjectCreate


def get_subjects_from_repo(db: Session, skip: int, limit: int) -> list[dict]:
    """ Hàm truy xuất môn học trong database. """
    result = db.execute(
        text(
            """
            SELECT MAMH, TENMH, TCLT, TCTH, MAKHOA
            FROM MONHOC
            ORDER BY MAMH
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        {"skip": skip, "limit": limit}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def count_all_subjects(db: Session) -> int:
    """ Hàm đếm môn học trong database. """
    return db.execute(text("SELECT COUNT(*) FROM MONHOC")).scalar()


def get_subject_from_repo(db: Session, subject_id: str) -> dict | None:
    """ Hàm truy xuất môn học trong database. """
    row = db.execute(
        text("SELECT MAMH, TENMH, TCLT, TCTH, MAKHOA FROM MONHOC WHERE MAMH = :id"),
        {"id": subject_id}
    ).fetchone()
    return dict(row._mapping) if row is not None else None


def search_subjects_from_repo(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất môn học trong database. """
    result = db.execute(
        text(
            """
            SELECT MAMH, TENMH, TCLT, TCTH, MAKHOA
            FROM MONHOC
            WHERE MAMH LIKE :keyword OR TENMH LIKE :keyword
            ORDER BY MAMH
            """
        ),
        {"keyword": f"%{keyword}%"}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def department_exists(db: Session, department_id: str) -> bool:
    """ Hàm kiểm tra môn học trong database. """
    return db.execute(
        text("SELECT 1 FROM KHOA WHERE MAKHOA = :id"),
        {"id": department_id}
    ).scalar() is not None


def subject_has_incompatible_assignments(
        db: Session,
        subject_id: str,
        department_id: str | None
) -> bool:
    """ Kiểm tra phân công hiện tại có trái khoa của môn học hay không. """
    if department_id is None:
        # NULL cannot satisfy RB23's equality-based department match.
        result = db.execute(
            text(
                """
                SELECT 1
                FROM GIANGDAY gd
                JOIN GIAOVIEN gv ON gv.MAGV = gd.MAGV
                WHERE gd.MAMH = :subject_id
                  AND gd.MAGV IS NOT NULL
                """
            ),
            {"subject_id": subject_id}
        )
    else:
        result = db.execute(
            text(
                """
                SELECT 1
                FROM GIANGDAY gd
                JOIN GIAOVIEN gv ON gv.MAGV = gd.MAGV
                WHERE gd.MAMH = :subject_id
                  AND gd.MAGV IS NOT NULL
                  AND (gv.MAKHOA IS NULL OR gv.MAKHOA <> :department_id)
                """
            ),
            {
                "subject_id": subject_id,
                "department_id": department_id
            }
        )
    return result.scalar() is not None


def subject_has_dependencies(db: Session, subject_id: str) -> bool:
    """ Hàm kiểm tra môn học trong database. """
    result = db.execute(
        text(
            """
            SELECT CASE WHEN
                EXISTS (SELECT 1 FROM DIEUKIEN WHERE MAMH = :id OR MAMH_TRUOC = :id)
                OR EXISTS (SELECT 1 FROM GIANGDAY WHERE MAMH = :id)
                OR EXISTS (SELECT 1 FROM KETQUATHI WHERE MAMH = :id)
            THEN 1 ELSE 0 END
            """
        ),
        {"id": subject_id}
    )
    return bool(result.scalar())


def create_subject_from_repo(db: Session, subject: SubjectCreate) -> None:
    """ Hàm thêm môn học vào database. """
    db.execute(
        text(
            """
            INSERT INTO MONHOC (MAMH, TENMH, TCLT, TCTH, MAKHOA)
            VALUES (:MAMH, :TENMH, :TCLT, :TCTH, :MAKHOA)
            """
        ),
        subject.model_dump()
    )


def update_subject_from_repo(db: Session, subject: SubjectCreate) -> int:
    """ Hàm cập nhật môn học trong database. """
    result = db.execute(
        text(
            """
            UPDATE MONHOC
            SET TENMH = :TENMH, TCLT = :TCLT, TCTH = :TCTH, MAKHOA = :MAKHOA
            WHERE MAMH = :MAMH
            """
        ),
        subject.model_dump()
    )
    return result.rowcount


def delete_subject_from_repo(db: Session, subject_id: str) -> int:
    """ Hàm xóa môn học khỏi database. """
    result = db.execute(
        text("DELETE FROM MONHOC WHERE MAMH = :id"),
        {"id": subject_id}
    )
    return result.rowcount
