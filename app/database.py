from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


def build_odbc_string() -> str:
    parts = [
        f"DRIVER={{{settings.db_driver}}}",
        f"SERVER={settings.db_server}",
        f"DATABASE={settings.db_name}",
    ]
    if settings.db_trusted_connection:
        parts.append("Trusted_Connection=yes")
    else:
        parts += [f"UID={settings.db_user}", f"PWD={settings.db_password}"]
    if settings.db_trust_server_cert:
        parts.append("TrustServerCertificate=yes")
    return ";".join(parts)


engine = create_engine(
    URL.create("mssql+pyodbc", query={"odbc_connect": build_odbc_string()}),
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()