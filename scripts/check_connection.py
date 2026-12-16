from sqlalchemy import text

from app.database import engine

TABLES = ["KHOA", "GIAOVIEN", "MONHOC", "DIEUKIEN",
          "LOP", "HOCVIEN", "GIANGDAY", "KETQUATHI"]

with engine.connect() as conn:
    print(conn.execute(text("SELECT @@VERSION")).scalar())
    for t in TABLES:
        n = conn.execute(text(f"SELECT COUNT(*) FROM dbo.{t}")).scalar()
        print(f"{t:10} {n}")