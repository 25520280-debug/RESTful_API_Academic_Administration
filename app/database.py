from sqlalchemy import create_engine

# Dùng để tạo URL chèn vào engine.
from sqlalchemy.engine import URL

# Dùng để tạo phiên làm việc, truy cập các kết nối.
from sqlalchemy.orm import sessionmaker, declarative_base

# Lớp cơ sở dùng chung cho các ORM Model.
Base = declarative_base()

# Lấy file đọc cấu hình.
from app.config import settings

def build_odbc_string() -> str:
    """ Hàm tạo ODBC Connection String. """
    parts = [
        f"DRIVER={settings.db_driver}",
        f"SERVER={settings.db_server}",
        f"DATABASE={settings.db_name}",
        f"Trusted_Connection=yes" if settings.db_trusted_connection else f"Trusted_Connection=no;UID={settings.db_user};PWD={settings.db_password}",
        f"TrustServerCertificate=" + ("yes" if settings.db_trust_server_cert else "no")
    ]

    return ";".join(parts)  # Nối các phần tử chuỗi trong danh sách.


engine = create_engine(
    URL.create("mssql+pyodbc", query={"odbc_connect": build_odbc_string()}),
    pool_pre_ping=True      # Kiểm tra kết nối trong Connection Pool xem có bị ngắt hay không
)

# Bộ tạo phiên làm việc.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """ Hàm tạo phiên làm việc (session). """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()