from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def get_all():
    return {"message" : "Get all students"}

@router.get("/{student_id}")
def get_student(student_id : str):
    return {
        "message" : "Found student !",
        "student_id" : student_id
    }