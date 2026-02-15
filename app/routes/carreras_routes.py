from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.models.carrera import Carrera

router = APIRouter(prefix="/getCarreras", tags=["Carreras"])

@router.get("/")
def getCarreras(db: Session = Depends(get_db)):
    return db.query(Carrera).all()