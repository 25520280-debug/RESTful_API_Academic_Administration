from app.database import SessionLocal
from sqlalchemy import text

def test_session():
    db = SessionLocal()

    try:
        result = db.execute(
            text("SELECT COUNT(*) FROM HOCVIEN")
        )

        total = result.scalar()
        print("Total students:", total)

    finally:
        db.close()

if __name__ == "__main__":
    test_session()