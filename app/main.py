from fastapi import FastAPI
from app.routers import (
    accounts_routers,
    classes_routers,
    departments_routers,
    exam_results_routers,
    prerequisites_routers,
    students_routers,
    statistics_routers,
    subjects_routers,
    teaching_assignments_routers,
    teachers_routers,
    auth_routers
)

from app.database import Base, engine
from app.models.accounts import TaiKhoan

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Academic Administration",
    description="Academic Administration",
    version="1.0"
)

app.include_router(
    accounts_routers.router,
    prefix="/accounts",
    tags=["Accounts"]
)

app.include_router(
    students_routers.router,
    prefix="/students",
    tags=["Students"]
)

app.include_router(
    classes_routers.router,
    prefix="/classes",
    tags=["Classes"]
)

app.include_router(
    departments_routers.router,
    prefix="/departments",
    tags=["Departments"]
)

app.include_router(
    teachers_routers.router,
    prefix="/teachers",
    tags=["Teachers"]
)

app.include_router(
    subjects_routers.router,
    prefix="/subjects",
    tags=["Subjects"]
)

app.include_router(
    prerequisites_routers.router,
    prefix="/prerequisites",
    tags=["Prerequisites"]
)

app.include_router(
    teaching_assignments_routers.router,
    prefix="/teaching-assignments",
    tags=["Teaching Assignments"]
)

app.include_router(
    statistics_routers.router,
    prefix="/statistics",
    tags=["Statistics"]
)

app.include_router(
    exam_results_routers.router,
    prefix="/exam-results",
    tags=["Exam Results"]
)

app.include_router(
    auth_routers.router,
    prefix="/auth",
    tags=["Authentication"]
)