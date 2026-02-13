from fastapi import FastAPI
from sqlalchemy import text
from app.database.database import engine
from app.database.base import Base

app = FastAPI(title="Infomatrix API")

Base.metadata.create_all(bind=engine)

@app.get("/")
def root():
    return {"message": "API Infomatrix funcionando "}

@app.get("/test-db")
def test_db():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        return {"database_response": result.scalar()}