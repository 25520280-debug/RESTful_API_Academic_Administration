from sqlalchemy.orm import Session
from sqlalchemy import text
from app.schemas.students_schemas import StudentCreate

def get_students_from_repo(
        db : Session,
        skip : int = 0,
        limit : int = 100
) -> list[dict] :
    """ Hàm truy xuất tất cả học viên trong database. """
    result = db.execute(
        text(
            # Tham số bind, được dùng nhằm lọc dữ liệu đầu vào.
            """
            SELECT * 
            FROM HOCVIEN
            ORDER BY MAHV
            OFFSET :skip ROWS
            FETCH NEXT :limit ROWS ONLY
            """
        ),
        {"skip": skip, "limit": limit}
    )
    return [
        # Trả về dictionary với key là tên cột, value là giá trị của dòng - cột tương ứng.
        dict(row._mapping)
        for row in result.fetchall()
    ]

def get_student_from_repo(
        db : Session,
        student_id: str
) -> dict :
    """ Hàm truy xuất học viên theo mã học viên trong database. """
    result = db.execute(
        text(
            """
            SELECT * 
            FROM HOCVIEN 
            WHERE MAHV = :student_id
            """
        ),
        {"student_id" : student_id}
    )
    row = result.fetchone()

    if row is None :
        return None

    return dict(row._mapping)

def search_students_from_repo(
        db : Session,
        name: str
) -> list[dict] :
    """ Hàm truy xuất học viên theo họ tên. """
    result = db.execute(
        text(
            """
            SELECT *
            FROM HOCVIEN
            WHERE HO + ' ' + TEN LIKE :name
               OR HO LIKE :name
               OR TEN LIKE :name
            ORDER BY MAHV
            """
        ),
        {"name": f"%{name}%"}
    )
    return [
        dict(row._mapping)
        for row in result.fetchall()
    ]

def count_all_students(db : Session) -> int :
    """ Hàm đếm số học viên trong database. """
    result = db.execute(
        text(
            """
            SELECT COUNT(*)
            FROM HOCVIEN
            """
        )
    )
    return result.scalar()

def create_student_from_repo(
        db : Session,
        stud : StudentCreate
) -> None:
    """ Hàm thêm học viên trong database. """
    db.execute(
        text(
            """
            INSERT INTO HOCVIEN (MAHV, HO, TEN, NGSINH, GIOITINH, MALOP)
            VALUES (:mahv, :ho, :ten, :ngsinh, :gioitinh, :malop)
            """
        ),
        {
            "mahv" : stud.MAHV,
            "ho" : stud.HO,
            "ten" : stud.TEN,
            "ngsinh" : stud.NGSINH,
            "gioitinh" : stud.GIOITINH,
            "malop" : stud.MALOP
        }
    )

def update_student_from_repo(
        db : Session,
        stud : StudentCreate
) -> int :
    """ Hàm cập nhật toàn phần dữ liệu từ database. """
    result = db.execute(
        text(
            """
            UPDATE HOCVIEN
            SET
                HO = :ho,
                TEN = :ten,
                NGSINH = :ngsinh,
                GIOITINH = :gioitinh,
                MALOP = :malop
            WHERE MAHV = :mahv
            """
        ),
        {
            "ho" : stud.HO,
            "ten" : stud.TEN,
            "ngsinh" : stud.NGSINH,
            "gioitinh" : stud.GIOITINH,
            "malop" : stud.MALOP,
            "mahv" : stud.MAHV
        }
    )
    return result.rowcount

def delete_student_from_repo(
        db : Session,
        stud_id : str
) -> int :
    """ Hàm xóa dữ liệu học viên từ database. """
    result = db.execute(
        text(
            """
            DELETE FROM HOCVIEN
            WHERE MAHV = :stud_id
            """
        ), {"stud_id" : stud_id}
    )
    return result.rowcount