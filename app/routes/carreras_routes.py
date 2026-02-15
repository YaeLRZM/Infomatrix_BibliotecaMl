from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.services.carreras_service import *
from app.auth.dependencies import require_permission
from app.schemas.carrera_schema import CarreraCreate, CarreraResponse

router = APIRouter(prefix="/carreras", tags=["Carreras"])

@router.get("/")
def getCarreras(db: Session = Depends(get_db)):
    return obtener_carreras(db)

@router.post("/", response_model=CarreraResponse)
def createCarrera(
    datos: CarreraCreate,
    db: Session = Depends(get_db),
    user = Depends(require_permission("crear_carrera"))
):
    try:
        return crear_carrera(db, datos.nombre, datos.codigo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{id_carrera}", response_model=CarreraResponse)
def updateCarrera(
    id_carrera: int,
    datos: CarreraCreate,
    db: Session = Depends(get_db),
    user = Depends(require_permission("editar_carrera"))
):
    try:
        return actualizar_carrera(
            db,
            id_carrera,
            datos.nombre,
            datos.codigo
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{id_carrera}")
def deleteCarrera(
    id_carrera: int,
    db: Session = Depends(get_db),
    user = Depends(require_permission("eliminar_carrera"))
):
    try:
        return eliminar_carrera(db, id_carrera)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))