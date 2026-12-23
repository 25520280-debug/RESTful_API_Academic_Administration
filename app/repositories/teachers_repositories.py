from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories.general_repositories import build_where_clause
from app.schemas.teachers_schemas import TeacherCreate

_TEACHER_COLUMNS = """
    MAGV, HOTEN, HOCVI, HOCHAM, GIOITINH, NGSINH, NGVL, HESO, MUCLUONG, MAKHOA
"""


def get_teachers_from_repo(
        db: Session,
        skip: int,
        limit: int,
        department_id: str | None = None,
        degree: str | None = None,
        academic_title: str | None = None
) -> list[dict]:
    """ Hàm truy xuất giáo viên trong database. """
    where, params = build_where_clause((
        ("MAKHOA", "department_id", department_id, "="),
        ("HOCVI", "degree", degree, "="),
        ("HOCHAM", "academic_title", academic_title, "=")
    ))
    params.update({"skip": skip, "limit": limit})
    result = db.execute(
        text(
            f"""
            SELECT {_TEACHER_COLUMNS} FROM GIAOVIEN
            {where}
            ORDER BY MAGV
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        params
    )
    return [dict(row._mapping) for row in result.fetchall()]


def count_teachers_from_repo(
        db: Session,
        department_id: str | None = None,
        degree: str | None = None,
        academic_title: str | None = None
) -> int:
    """ Hàm đếm giáo viên trong database. """
    where, params = build_where_clause((
        ("MAKHOA", "department_id", department_id, "="),
        ("HOCVI", "degree", degree, "="),
        ("HOCHAM", "academic_title", academic_title, "=")
    ))
    return db.execute(text(f"SELECT COUNT(*) FROM GIAOVIEN{where}"), params).scalar()


def get_teacher_from_repo(db: Session, teacher_id: str) -> dict | None:
    """ Hàm truy xuất giáo viên trong database. """
    row = db.execute(
        text(f"SELECT {_TEACHER_COLUMNS} FROM GIAOVIEN WHERE MAGV = :id"),
        {"id": teacher_id}
    ).fetchone()
    return dict(row._mapping) if row is not None else None


def search_teachers_from_repo(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất giáo viên trong database. """
    result = db.execute(
        text(
            f"""
            SELECT {_TEACHER_COLUMNS}
            FROM GIAOVIEN
            WHERE MAGV LIKE :keyword OR HOTEN LIKE :keyword
            ORDER BY MAGV
            """
        ),
        {"keyword": f"%{keyword}%"}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def department_exists(db: Session, department_id: str) -> bool:
    """ Hàm kiểm tra giáo viên trong database. """
    return db.execute(
        text("SELECT 1 FROM KHOA WHERE MAKHOA = :id"),
        {"id": department_id}
    ).scalar() is not None


def teacher_is_department_head(db: Session, teacher_id: str) -> bool:
    """ Hàm kiểm tra giáo viên trong database. """
    return db.execute(
        text("SELECT 1 FROM KHOA WHERE TRGKHOA = :id"),
        {"id": teacher_id}
    ).scalar() is not None


def teacher_has_assignments(db: Session, teacher_id: str) -> bool:
    """ Hàm kiểm tra giáo viên trong database. """
    return db.execute(
        text("SELECT 1 FROM GIANGDAY WHERE MAGV = :id"),
        {"id": teacher_id}
    ).scalar() is not None


def teacher_has_assignments_outside_department(
        db: Session,
        teacher_id: str,
        department_id: str | None
) -> bool:
    """ Hàm kiểm tra giáo viên trong database. """
    if department_id is None:
        return teacher_has_assignments(db, teacher_id)
    return db.execute(
        text(
            """
            SELECT 1
            FROM GIANGDAY gd
            JOIN MONHOC mh ON mh.MAMH = gd.MAMH
            WHERE gd.MAGV = :teacher_id
              AND (mh.MAKHOA IS NULL OR mh.MAKHOA <> :department_id)
            """
        ),
        {"teacher_id": teacher_id, "department_id": department_id}
    ).scalar() is not None


def teacher_salary_conflicts(db: Session, teacher: TeacherCreate) -> bool:
    """ Hàm kiểm tra giáo viên trong database. """
    return db.execute(
        text(
            """
            SELECT 1 FROM GIAOVIEN
            WHERE MAGV <> :teacher_id
              AND ((HOCVI = :degree) OR (HOCVI IS NULL AND :degree IS NULL))
              AND ((HOCHAM = :academic_title) OR (HOCHAM IS NULL AND :academic_title IS NULL))
              AND ((HESO = :coefficient) OR (HESO IS NULL AND :coefficient IS NULL))
              AND NOT ((MUCLUONG = :salary) OR (MUCLUONG IS NULL AND :salary IS NULL))
            """
        ),
        {
            "teacher_id": teacher.MAGV,
            "degree": teacher.HOCVI,
            "academic_title": teacher.HOCHAM,
            "coefficient": teacher.HESO,
            "salary": teacher.MUCLUONG
        }
    ).scalar() is not None


def create_teacher_from_repo(db: Session, teacher: TeacherCreate) -> None:
    """ Hàm thêm giáo viên vào database. """
    db.execute(
        text(
            """
            INSERT INTO GIAOVIEN
                (MAGV, HOTEN, HOCVI, HOCHAM, GIOITINH, NGSINH, NGVL, HESO, MUCLUONG, MAKHOA)
            VALUES
                (:MAGV, :HOTEN, :HOCVI, :HOCHAM, :GIOITINH, :NGSINH, :NGVL, :HESO, :MUCLUONG, :MAKHOA)
            """
        ),
        teacher.model_dump()
    )


def update_teacher_from_repo(db: Session, teacher: TeacherCreate) -> int:
    """ Hàm cập nhật giáo viên trong database. """
    result = db.execute(
        text(
            """
            UPDATE GIAOVIEN
            SET HOTEN = :HOTEN, HOCVI = :HOCVI, HOCHAM = :HOCHAM,
                GIOITINH = :GIOITINH, NGSINH = :NGSINH, NGVL = :NGVL,
                HESO = :HESO, MUCLUONG = :MUCLUONG, MAKHOA = :MAKHOA
            WHERE MAGV = :MAGV
            """
        ),
        teacher.model_dump()
    )
    return result.rowcount


def delete_teacher_from_repo(db: Session, teacher_id: str) -> int:
    """ Hàm xóa giáo viên khỏi database. """
    result = db.execute(
        text("DELETE FROM GIAOVIEN WHERE MAGV = :id"),
        {"id": teacher_id}
    )
    return result.rowcount
