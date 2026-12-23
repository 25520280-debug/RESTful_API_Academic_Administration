# Dùng để làm việc với đường dẫn.
from pathlib import Path

# BaseSettings giúp đọc cấu hình từ environment, SettingsConfigDict dùng để thiết lập cách đọc.
from pydantic_settings import BaseSettings, SettingsConfigDict

# __file__ là đường dẫn hiện tại, resolve trả về đầy đủ đường dẫn, parent lấy thư mục cha.
# BASE_DIR hiện tại là AcademicAdministration.
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """ Cấu hình Setting cho việc đọc dữ liệu. """
    db_server: str  # Không gán mặc định vì bắt buộc phải nhập.
    db_name: str = "QuanLyGiaoVu"
    db_driver: str = "ODBC Driver 18 for SQL Server"
    db_trusted_connection: bool = True
    db_trust_server_cert: bool = True
    db_user: str = ""
    db_password: str = ""
    secret_key: str

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

settings = Settings()