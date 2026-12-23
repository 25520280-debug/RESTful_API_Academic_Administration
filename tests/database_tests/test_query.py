from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, get_db
from sqlalchemy import text

app = FastAPI(
    title="Academic Administration",
    description="",
    version="1.0"
)

@app.get("/students")
def read_all(db : Session = Depends(get_db)):
    results = db.execute(
        text("SELECT * FROM HOCVIEN")
    )
    return {
        f"{k}" : f"{v[0] + ' ' + v[1]}" for [k, *v] in results.fetchall()
    }