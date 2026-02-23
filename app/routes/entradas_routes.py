from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.auth.dependencies import require_permission
from app.schemas.entrada_schema import EntradaCreate
from app.services.entradas_service import registrar_entrada, obtener_entradas

router = APIRouter(prefix="/entradas", tags=["Entradas a Biblioteca"])

@router.post("")
def crear_entrada(
    data: EntradaCreate, 
    db: Session = Depends(get_db),
    user = Depends(require_permission("registrar_asistencia")) # Permiso requerido
):
    try:
        return registrar_entrada(db, data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("")
def listar_entradas(
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_asistencia")) # Permiso requerido
):
    return obtener_entradas(db)