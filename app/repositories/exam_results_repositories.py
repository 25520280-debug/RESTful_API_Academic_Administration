from sqlalchemy.orm import Session
from sqlalchemy import text

def has_students_exam(
        db : Session,
        stud_id : str
):
    """ Hàm kiểm tra học viên đã từng thi hay chưa. """
    result = db.execute(
        text(
            """
            SELECT CASE
                WHEN EXISTS (
                    SELECT *
                    FROM KETQUATHI
                    WHERE MAHV = :stud_id
                )
                THEN 1
                ELSE 0
            END
            """
        ), {"stud_id": stud_id}
    )
    return bool(result.scalar())