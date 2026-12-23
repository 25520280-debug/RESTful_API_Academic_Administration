from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories.general_repositories import build_where_clause
from app.schemas.prerequisites_schemas import PrerequisiteCreate, PrerequisiteUpdate


def get_prerequisites_from_repo(
        db: Session,
        skip: int,
        limit: int,
        subject_id: str | None = None,
        prerequisite_id: str | None = None
) -> list[dict]:
    """ Hàm truy xuất môn học tiên quyết trong database. """
    where, params = build_where_clause((
        ("MAMH", "subject_id", subject_id, "="),
        ("MAMH_TRUOC", "prerequisite_id", prerequisite_id, "=")
    ))
    params.update({"skip": skip, "limit": limit})
    result = db.execute(
        text(
            f"""
            SELECT MAMH, MAMH_TRUOC FROM DIEUKIEN
            {where}
            ORDER BY MAMH, MAMH_TRUOC
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        params
    )
    return [dict(row._mapping) for row in result.fetchall()]


def count_prerequisites_from_repo(
        db: Session,
        subject_id: str | None = None,
        prerequisite_id: str | None = None
) -> int:
    """ Hàm đếm môn học tiên quyết trong database. """
    where, params = build_where_clause((
        ("MAMH", "subject_id", subject_id, "="),
        ("MAMH_TRUOC", "prerequisite_id", prerequisite_id, "=")
    ))
    return db.execute(text(f"SELECT COUNT(*) FROM DIEUKIEN{where}"), params).scalar()


def get_prerequisites_for_subject(db: Session, subject_id: str) -> list[dict]:
    """ Hàm truy xuất môn học tiên quyết trong database. """
    result = db.execute(
        text(
            """
            SELECT MAMH, MAMH_TRUOC FROM DIEUKIEN
            WHERE MAMH = :subject_id
            ORDER BY MAMH_TRUOC
            """
        ),
        {"subject_id": subject_id}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def get_dependent_assignments_without_valid_prerequisite(
        db: Session,
        subject_id: str,
        prerequisite_id: str
) -> list[dict]:
    """Truy xuất phân công phụ thuộc chưa có lịch tiên quyết hợp lệ."""
    result = db.execute(
        text(
            """
            SELECT d.MALOP, d.MAMH
            FROM GIANGDAY AS d
            WHERE d.MAMH = :subject_id
              AND NOT EXISTS (
                  SELECT 1
                  FROM GIANGDAY AS p
                  WHERE p.MALOP = d.MALOP
                    AND p.MAMH = :prerequisite_id
                    AND p.DENNGAY < d.TUNGAY
              )
            ORDER BY d.MALOP
            """
        ),
        {
            "subject_id": subject_id,
            "prerequisite_id": prerequisite_id
        }
    )
    return [dict(row._mapping) for row in result.fetchall()]


def prerequisite_exists(
        db: Session,
        subject_id: str,
        prerequisite_id: str,
        exclude_pair: tuple[str, str] | None = None
) -> bool:
    """ Hàm kiểm tra môn học tiên quyết trong database. """
    exclude_clause = ""
    params = {
        "subject_id": subject_id,
        "prerequisite_id": prerequisite_id
    }
    if exclude_pair is not None:
        exclude_clause = """
            AND NOT (
                MAMH = :exclude_subject_id
                AND MAMH_TRUOC = :exclude_prerequisite_id
            )
        """
        params.update({
            "exclude_subject_id": exclude_pair[0],
            "exclude_prerequisite_id": exclude_pair[1]
        })

    result = db.execute(
        text(
            f"""
            SELECT 1 FROM DIEUKIEN
            WHERE MAMH = :subject_id AND MAMH_TRUOC = :prerequisite_id
            {exclude_clause}
            """
        ),
        params
    )
    return result.scalar() is not None


def subject_exists(db: Session, subject_id: str) -> bool:
    """ Hàm kiểm tra môn học tiên quyết trong database. """
    return db.execute(
        text("SELECT 1 FROM MONHOC WHERE MAMH = :id"),
        {"id": subject_id}
    ).scalar() is not None


def create_prerequisite_from_repo(db: Session, prerequisite: PrerequisiteCreate) -> None:
    """ Hàm thêm môn học tiên quyết vào database. """
    db.execute(
        text("INSERT INTO DIEUKIEN (MAMH, MAMH_TRUOC) VALUES (:MAMH, :MAMH_TRUOC)"),
        prerequisite.model_dump()
    )


def update_prerequisite_from_repo(db: Session, prerequisite: PrerequisiteUpdate) -> int:
    """ Hàm cập nhật môn học tiên quyết trong database. """
    result = db.execute(
        text(
            """
            UPDATE DIEUKIEN
            SET MAMH = :MAMH, MAMH_TRUOC = :MAMH_TRUOC
            WHERE MAMH = :OLD_MAMH AND MAMH_TRUOC = :OLD_MAMH_TRUOC
            """
        ),
        prerequisite.model_dump()
    )
    return result.rowcount


def delete_prerequisite_from_repo(
        db: Session,
        subject_id: str,
        prerequisite_id: str
) -> int:
    """ Hàm xóa môn học tiên quyết khỏi database. """
    result = db.execute(
        text(
            """
            DELETE FROM DIEUKIEN
            WHERE MAMH = :subject_id AND MAMH_TRUOC = :prerequisite_id
            """
        ),
        {"subject_id": subject_id, "prerequisite_id": prerequisite_id}
    )
    return result.rowcount
