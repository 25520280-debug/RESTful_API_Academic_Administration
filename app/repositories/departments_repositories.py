from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.departments_schemas import DepartmentCreate


def get_departments_from_repo(db: Session, skip: int, limit: int) -> list[dict]:
    """ Hàm truy xuất khoa trong database. """
    result = db.execute(
        text(
            """
            SELECT MAKHOA, TENKHOA, NGTLAP, TRGKHOA
            FROM KHOA
            ORDER BY MAKHOA
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        {"skip": skip, "limit": limit}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def count_all_departments(db: Session) -> int:
    """ Hàm đếm khoa trong database. """
    return db.execute(text("SELECT COUNT(*) FROM KHOA")).scalar()


def get_department_from_repo(db: Session, department_id: str) -> dict | None:
    """ Hàm truy xuất khoa trong database. """
    result = db.execute(
        text("SELECT MAKHOA, TENKHOA, NGTLAP, TRGKHOA FROM KHOA WHERE MAKHOA = :id"),
        {"id": department_id}
    ).fetchone()
    return dict(result._mapping) if result is not None else None


def search_departments_from_repo(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất khoa trong database. """
    result = db.execute(
        text(
            """
            SELECT MAKHOA, TENKHOA, NGTLAP, TRGKHOA
            FROM KHOA
            WHERE MAKHOA LIKE :keyword OR TENKHOA LIKE :keyword
            ORDER BY MAKHOA
            """
        ),
        {"keyword": f"%{keyword}%"}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def department_head_is_qualified(
        db: Session,
        teacher_id: str,
        department_id: str
) -> bool:
    """ Hàm kiểm tra khoa trong database. """
    result = db.execute(
        text(
            """
            SELECT 1 FROM GIAOVIEN
            WHERE MAGV = :teacher_id
              AND MAKHOA = :department_id
              AND HOCVI IN (N'TS', N'PTS')
            """
        ),
        {"teacher_id": teacher_id, "department_id": department_id}
    )
    return result.scalar() is not None


def department_has_dependencies(db: Session, department_id: str) -> bool:
    """ Hàm kiểm tra khoa trong database. """
    result = db.execute(
        text(
            """
            SELECT CASE WHEN
                EXISTS (SELECT 1 FROM GIAOVIEN WHERE MAKHOA = :id)
                OR EXISTS (SELECT 1 FROM MONHOC WHERE MAKHOA = :id)
            THEN 1 ELSE 0 END
            """
        ),
        {"id": department_id}
    )
    return bool(result.scalar())


def create_department_from_repo(db: Session, department: DepartmentCreate) -> None:
    """ Hàm thêm khoa vào database. """
    db.execute(
        text(
            """
            INSERT INTO KHOA (MAKHOA, TENKHOA, NGTLAP, TRGKHOA)
            VALUES (:id, :name, :established, NULL)
            """
        ),
        {
            "id": department.MAKHOA,
            "name": department.TENKHOA,
            "established": department.NGTLAP
        }
    )


def update_department_from_repo(db: Session, department: DepartmentCreate) -> int:
    """ Hàm cập nhật khoa trong database. """
    result = db.execute(
        text(
            """
            UPDATE KHOA
            SET TENKHOA = :name, NGTLAP = :established, TRGKHOA = :head_id
            WHERE MAKHOA = :id
            """
        ),
        {
            "id": department.MAKHOA,
            "name": department.TENKHOA,
            "established": department.NGTLAP,
            "head_id": department.TRGKHOA
        }
    )
    return result.rowcount


def delete_department_from_repo(db: Session, department_id: str) -> int:
    """ Hàm xóa khoa khỏi database. """
    result = db.execute(
        text("DELETE FROM KHOA WHERE MAKHOA = :id"),
        {"id": department_id}
    )
    return result.rowcount
