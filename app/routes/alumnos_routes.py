from fastapi import APIRouter, Depends, HTTPException
from app.services.alumnos_service import *
from app.auth.dependencies import require_permission
from app.database.database import get_db
from app.schemas.alumno_schema import AlumnoCreate, AlumnoUpdate

router = APIRouter(prefix="/alumnos", tags=["Alumnos"])

@router.post("/")
def createAlumno(
    data: AlumnoCreate,
    db: Session = Depends(get_db)
):
    try:
        return crear_alumno(db, data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    
@router.get("/")
def getAlumnos(
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_alumnos"))
):
    return obtener_alumnos(db)

@router.get("/{id_alumno}")
def getAlumno(
    id_alumno: int,
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_alumnos"))
):
    try:
        return obtener_alumno(db, id_alumno)
    except ValueError as e:
        raise HTTPException(404, str(e))
    
@router.put("/{id_alumno}")
def updateAlumno(
    id_alumno: int,
    data: AlumnoUpdate,
    db: Session = Depends(get_db),
    user = Depends(require_permission("editar_alumno"))
):
    try:
        return actualizar_alumno(db, id_alumno, data)
    except ValueError as e:
        raise HTTPException(404, str(e))

@router.patch("/{id_alumno}")
def toggleEstado(
    id_alumno: int,
    db: Session = Depends(get_db),
    user = Depends(require_permission("editar_alumno")) 
):
    try:
        return cambiar_estado_alumno(db, id_alumno)
    except ValueError as e:
        raise HTTPException(404, str(e))
