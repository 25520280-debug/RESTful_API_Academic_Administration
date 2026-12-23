from sqlalchemy.orm import Session
from sqlalchemy import text
from app.schemas.classes_schemas import ClassCreate

def get_classes_from_repo(
        db: Session,
        skip: int = 0,
        limit: int = 10
) -> list[dict]:
    """ Lấy danh sách lớp với sĩ số thực tế. """
    result = db.execute(
        text(
            """
            SELECT l.MALOP, l.TENLOP, l.TRGLOP,
                   (SELECT COUNT(*) FROM HOCVIEN h WHERE h.MALOP = l.MALOP) AS SISO,
                   l.MAGVCN
            FROM LOP l
            ORDER BY l.MALOP
            OFFSET :skip ROWS
            FETCH NEXT :limit ROWS ONLY
            """
        ),
        {"skip": skip, "limit": limit}
    )
    return [dict(row._mapping) for row in result.fetchall()]

def count_all_classes(db: Session) -> int:
    """ Hàm đếm lớp học trong database. """
    result = db.execute(text("SELECT COUNT(*) FROM LOP"))
    return result.scalar()

def get_class_from_repo(db: Session, class_id: str) -> dict | None:
    """ Hàm truy xuất lớp theo mã lớp. """
    result = db.execute(
        text(
            """
            SELECT l.MALOP, l.TENLOP, l.TRGLOP,
                   (SELECT COUNT(*) FROM HOCVIEN h WHERE h.MALOP = l.MALOP) AS SISO,
                   l.MAGVCN
            FROM LOP l
            WHERE l.MALOP = :class_id
            """
        ),
        {"class_id": class_id}
    )

    row = result.fetchone()

    if row is None:
        return None

    return dict(row._mapping)

def search_classes_from_repo(db: Session, keyword: str) -> list[dict]:
    """ Hàm truy xuất lớp học trong database. """
    result = db.execute(
        text(
            """
            SELECT l.MALOP, l.TENLOP, l.TRGLOP,
                   (SELECT COUNT(*) FROM HOCVIEN h WHERE h.MALOP = l.MALOP) AS SISO,
                   l.MAGVCN
            FROM LOP l
            WHERE l.MALOP LIKE :keyword OR l.TENLOP LIKE :keyword
            ORDER BY l.MALOP
            """
        ),
        {"keyword": f"%{keyword}%"}
    )
    return [dict(row._mapping) for row in result.fetchall()]

def teacher_exists(db: Session, teacher_id: str) -> bool:
    """ Hàm kiểm tra lớp học trong database. """
    result = db.execute(
        text("SELECT 1 FROM GIAOVIEN WHERE MAGV = :teacher_id"),
        {"teacher_id": teacher_id}
    )
    return result.scalar() is not None

def student_belongs_to_class(db: Session, student_id: str, class_id: str) -> bool:
    """ Hàm kiểm tra lớp học trong database. """
    result = db.execute(
        text(
            """
            SELECT 1
            FROM HOCVIEN
            WHERE MAHV = :student_id AND MALOP = :class_id
            """
        ),
        {"student_id": student_id, "class_id": class_id}
    )
    return result.scalar() is not None

def class_has_students(db: Session, class_id: str) -> bool:
    """ Hàm kiểm tra lớp học trong database. """
    result = db.execute(
        text("SELECT 1 FROM HOCVIEN WHERE MALOP = :class_id"),
        {"class_id": class_id}
    )
    return result.scalar() is not None

def class_has_teaching_assignments(db: Session, class_id: str) -> bool:
    """ Hàm kiểm tra lớp học trong database. """
    result = db.execute(
        text("SELECT 1 FROM GIANGDAY WHERE MALOP = :class_id"),
        {"class_id": class_id}
    )
    return result.scalar() is not None

def create_class_from_repo(db: Session, class_data: ClassCreate) -> None:
    """ Hàm thêm lớp học vào database. """
    db.execute(
        text(
            """
            INSERT INTO LOP (MALOP, TENLOP, TRGLOP, SISO, MAGVCN)
            VALUES (:class_id, :name, NULL, 0, :homeroom_teacher_id)
            """
        ),
        {
            "class_id": class_data.MALOP,
            "name": class_data.TENLOP,
            "homeroom_teacher_id": class_data.MAGVCN
        }
    )

def update_class_from_repo(db: Session, class_data: ClassCreate) -> int:
    """ Hàm cập nhật lớp học trong database. """
    result = db.execute(
        text(
            """
            UPDATE LOP
            SET TENLOP = :name, TRGLOP = :leader_id, MAGVCN = :homeroom_teacher_id
            WHERE MALOP = :class_id
            """
        ),
        {
            "name": class_data.TENLOP,
            "leader_id": class_data.TRGLOP,
            "homeroom_teacher_id": class_data.MAGVCN,
            "class_id": class_data.MALOP
        }
    )
    return result.rowcount

def delete_class_from_repo(db: Session, class_id: str) -> int:
    """ Hàm xóa lớp học khỏi database. """
    result = db.execute(
        text("DELETE FROM LOP WHERE MALOP = :class_id"),
        {"class_id": class_id}
    )
    return result.rowcount

def sync_class_size_from_repo(db: Session, class_id: str) -> None:
    """ Hàm kiểm tra lớp học trong database. """
    db.execute(
        text(
            """
            UPDATE LOP
            SET SISO = (SELECT COUNT(*) FROM HOCVIEN WHERE MALOP = :class_id)
            WHERE MALOP = :class_id
            """
        ),
        {"class_id": class_id}
    )

def clear_class_leader_from_repo(db: Session, student_id: str) -> None:
    """ Hàm kiểm tra lớp học trong database. """
    db.execute(
        text("UPDATE LOP SET TRGLOP = NULL WHERE TRGLOP = :student_id"),
        {"student_id": student_id}
    )