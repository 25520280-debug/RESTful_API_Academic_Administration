from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import (
    require_business_create,
    require_business_delete,
    require_business_read,
    require_business_update
)
from app.database import get_db
from app.routers.general_routers import http_exception_for_error
from app.core.exceptions import (
    ResourceNotFoundError,
    InvalidInputError,
    ResourceConflictError,
    DuplicateResourceError
)
from app.services.students_services import (
    get_all_students,
    get_student_by_id,
    search_students_by_name,
    create_student,
    update_student,
    delete_student
)
from app.schemas.students_schemas import (
    StudentResponse,
    StudentListResponse,
    StudentCreate
)
from app.schemas.general_schemas import MessageResponse

router = APIRouter()

@router.get(
    "/",
    response_model=StudentListResponse,
    dependencies=[Depends(require_business_read)]
)
def get_students(
        db : Session = Depends(get_db),
        skip : int = Query(default=0, ge = 0),
        limit : int = Query(default=10, ge = 1, le = 100)
):
    """ Endpoint truy xuất tất cả học viên. """
    return get_all_students(db, skip, limit)

@router.get(
    "/search",
    response_model=list[StudentResponse],
    dependencies=[Depends(require_business_read)]
)
def search_students(
        name: str = Query(min_length=1),    # Dữ liệu truyền vào yêu cầu có ít nhất 1 kí tự.
        db : Session = Depends(get_db)
):
    """ Endpoint tìm học viên theo họ tên. """
    try: return search_students_by_name(db, name)

    except InvalidInputError as e :
        raise http_exception_for_error(e)

@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    dependencies=[Depends(require_business_read)]
)
def get_student(
        student_id: str,
        db : Session = Depends(get_db)
):
    """ Endpoint lấy học viên theo mã học viên. """
    try : return get_student_by_id(db, student_id)

    except ResourceNotFoundError as e :
        raise http_exception_for_error(e)

@router.post(
    "/",
    response_model=MessageResponse,
    status_code=201,
    dependencies=[Depends(require_business_create)]
)
def post_student(
        mahv: str = Query(..., min_length=1, max_length=5),
        ho: str = Query(..., min_length=1, max_length=40),
        ten: str = Query(..., min_length=1, max_length=10),
        ngsinh: date = Query(...),
        gioitinh: str = Query(..., min_length=1, max_length=3),
        malop: str = Query(..., min_length=3, max_length=3),
        *,
        db : Session = Depends(get_db)
):
    """ Endpoint tạo dữ liệu học viên mới. """
    stud = StudentCreate(
        MAHV=mahv,
        HO=ho,
        TEN=ten,
        NGSINH=ngsinh,
        GIOITINH=gioitinh,
        MALOP=malop
    )
    try : create_student(db, stud)

    except InvalidInputError as e :
        raise http_exception_for_error(e)
    except ResourceNotFoundError as e :
        raise http_exception_for_error(e)
    except DuplicateResourceError as e :
        raise http_exception_for_error(e)

    return {
        "message": "Student created successfully !",
    }

@router.put(
    "/",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_update)]
)
def put_student(
        mahv: str = Query(..., min_length=1, max_length=5),
        ho: str = Query(..., min_length=1, max_length=40),
        ten: str = Query(..., min_length=1, max_length=10),
        ngsinh: date = Query(...),
        gioitinh: str = Query(..., min_length=1, max_length=3),
        malop: str = Query(..., min_length=3, max_length=3),
        *,
        db : Session = Depends(get_db)
):
    """ Endpoint cập nhật toàn phần dữ liệu học viên. """
    stud = StudentCreate(
        MAHV=mahv,
        HO=ho,
        TEN=ten,
        NGSINH=ngsinh,
        GIOITINH=gioitinh,
        MALOP=malop
    )
    try :
        result = update_student(db, stud)
        if result is None :
            return {"message": "Student information is already up to date !"}

    except ResourceNotFoundError as e :
        raise http_exception_for_error(e)
    except InvalidInputError as e :
        raise http_exception_for_error(e)

    return {
        "message": "Student updated successfully !",
    }

@router.delete(
    "/{student_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_business_delete)]
)
def delete_student_by_id(
        student_id : str,
        db : Session = Depends(get_db)
):
    """ Endpoint xóa dữ liệu học viên theo mã học viên. """
    try : delete_student(db, student_id)

    except ResourceNotFoundError as e :
        raise http_exception_for_error(e)

    except ResourceConflictError as e:
        raise http_exception_for_error(e)
    return {
        "message" : "Student deleted successfully !"
    }