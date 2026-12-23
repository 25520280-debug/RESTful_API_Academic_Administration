from sqlalchemy import Column, String, Boolean

from app.core.roles import BaseRole, create_role
from app.database import Base

class TaiKhoan(Base):
    __tablename__ = "TAIKHOAN"

    TENDANGNHAP =   Column(String(50), primary_key=True, index=True)
    MATKHAU     =   Column(String(255), nullable=False)
    VAITRO      =   Column(String(20), nullable=False)
    TRANGTHAI   =   Column(Boolean, nullable=False, default=True)

    def is_active(self) -> bool:
        """Kiểm tra trạng thái tài khoản."""
        return self.TRANGTHAI

    def has_role(self, role: str) -> bool:
        """Kiểm tra vai trò tài khoản."""
        return self.VAITRO == role

    def get_role(self) -> BaseRole:
        """Tạo đối tượng vai trò từ vai trò hiện tại của tài khoản."""
        return create_role(self.VAITRO)

    def deactivate(self):
        """Vô hiệu hóa tài khoản."""
        self.TRANGTHAI = False

    def activate(self):
        """Kích hoạt tài khoản."""
        self.TRANGTHAI = True