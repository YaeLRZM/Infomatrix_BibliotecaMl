from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.auth.dependencies import require_permission  # <-- 1. Importamos la dependencia de seguridad
from app.schemas.usuario_schema import UsuarioCreate, UsuarioUpdate
from app.services.usuarios_service import *

router = APIRouter(prefix="/personal", tags=["Gestión de Personal"])

@router.get("/")
def get_personal(
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_usuarios"))  # <-- 2. Protegemos lectura
):
    return obtener_usuarios_personal(db)

@router.post("/")
def create_personal(
    data: UsuarioCreate, 
    db: Session = Depends(get_db),
    user = Depends(require_permission("crear_usuario"))  # <-- 3. Protegemos creación
):
    try:
        return crear_usuario_personal(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{id_usuario}")
def update_personal(
    id_usuario: int, 
    data: UsuarioUpdate, 
    db: Session = Depends(get_db),
    user = Depends(require_permission("editar_usuario"))  # <-- 4. Protegemos edición
):
    try:
        return actualizar_usuario_personal(db, id_usuario, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/{id_usuario}/estado")
def toggle_estado_personal(
    id_usuario: int, 
    db: Session = Depends(get_db),
    user = Depends(require_permission("eliminar_usuario"))  # <-- 5. Protegemos desactivación
):
    try:
        return cambiar_estado_usuario(db, id_usuario)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))