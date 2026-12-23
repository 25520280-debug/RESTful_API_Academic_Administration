from app.database import engine
from sqlalchemy import text

def test_connection():
    with engine.connect() as connection:
        # execute trả về một đối tượng Result là một tập kết quả dạng bảng.
        result = connection.execute(
            text("SELECT DB_NAME()")
        )
        # scalar() trả về giá trị đầu tiên của cột đầu tiên trong bảng.
        print("Connected database:", result.scalar())