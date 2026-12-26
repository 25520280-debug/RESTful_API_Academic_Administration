from sqlalchemy import text
from sqlalchemy.orm import Session
from app.models.accounts import TaiKhoan

def get_account_by_username(
    db: Session,
    username: str
):
    """Tìm tài khoản theo tên đăng nhập."""

    result = db.execute(
        text(
        """
        SELECT TENDANGNHAP, MATKHAU, VAITRO, TRANGTHAI
        FROM TAIKHOAN
        WHERE TENDANGNHAP = :username
        """),
        {"username": username}
    )

    row = result.fetchone()

    if row is None:
        return None

    return TaiKhoan(**row._mapping)


def create_account(
    db: Session,
    username: str,
    hashed_password: str,
    role: str,
    is_active: bool = False
):
    """Thêm tài khoản mới."""

    db.execute(
        text(
            """
            INSERT INTO TAIKHOAN (
                TENDANGNHAP,
                MATKHAU,
                VAITRO,
                TRANGTHAI
            )
            VALUES (
                :username,
                :password,
                :role,
                :status
            )
            """
        ),
        {
            "username": username,
            "password": hashed_password,
            "role": role,
            "status": is_active
        }
    )


def count_accounts(db: Session) -> int:
    """Đếm tài khoản trong database."""
    return db.execute(text("SELECT COUNT(*) FROM TAIKHOAN")).scalar()


def get_accounts(
        db: Session,
        skip: int,
        limit: int
) -> list[dict]:
    """Lấy danh sách tài khoản không gồm mật khẩu."""
    result = db.execute(
        text(
            """
            SELECT TENDANGNHAP, VAITRO, TRANGTHAI
            FROM TAIKHOAN
            ORDER BY TENDANGNHAP
            OFFSET :skip ROWS FETCH NEXT :limit ROWS ONLY
            """
        ),
        {"skip": skip, "limit": limit}
    )
    return [dict(row._mapping) for row in result.fetchall()]


def update_account_status(
        db: Session,
        username: str,
        is_active: bool
) -> int:
    """Cập nhật trạng thái tài khoản."""
    result = db.execute(
        text(
            """
            UPDATE TAIKHOAN
            SET TRANGTHAI = :is_active
            WHERE TENDANGNHAP = :username
            """
        ),
        {"username": username, "is_active": is_active}
    )
    return result.rowcount


def delete_account(db: Session, username: str) -> int:
    result = db.execute(
        text("DELETE FROM TAIKHOAN WHERE TENDANGNHAP = :username"),
        {"username": username}
    )
    return result.rowcount


def admin_account_exists(db: Session) -> bool:
    """Kiểm tra đã có tài khoản Admin hay chưa."""
    return db.execute(
        text("SELECT 1 FROM TAIKHOAN WHERE VAITRO = :role"),
        {"role": "Admin"}
    ).scalar() is not None


def count_active_admin_accounts(db: Session) -> int:
    """Đếm số tài khoản Admin đang hoạt động."""
    return db.execute(
        text(
            """
            SELECT COUNT(*)
            FROM TAIKHOAN
            WHERE VAITRO = :role AND TRANGTHAI = :is_active
            """
        ),
        {"role": "Admin", "is_active": True}
    ).scalar()