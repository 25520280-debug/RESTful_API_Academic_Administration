from fastapi import FastAPI
from app.routers import students
from app.core.security import (create_access_token, verify_token)
app = FastAPI(
    title="Academic Administration",
    description="API Quan ly Giao vu.",
    version="1.0"
)

app.include_router(
    students.router,
    prefix="/students",
    tags=["Students"]
)

@app.get("/test_token")
def test_token():
    token = create_access_token({
        "sub"   : "HV001",
        "role"  : "HOCVIEN"
    })

    payload = verify_token(token)

    return {
        "token" : token,
        "payload" : payload
    }