from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.auth.dependencies import require_permission
from app.services.reportes_service import obtener_datos_dashboard, generar_reporte_csv
from app.services.reportes_service import obtener_prediccion_afluencia

router = APIRouter(prefix="/reportes", tags=["Reportes y Dashboard"])

@router.get("/dashboard")
def get_dashboard(
    fecha_inicio: str = None, 
    fecha_fin: str = None, 
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_reportes")) 
):
    return obtener_datos_dashboard(db, fecha_inicio, fecha_fin)

@router.get("/exportar")
def exportar_entradas_csv(
    fecha_inicio: str = None, 
    fecha_fin: str = None, 
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_reportes"))
):
    return generar_reporte_csv(db, fecha_inicio, fecha_fin)

@router.get("/prediccion")
def get_prediccion(
    db: Session = Depends(get_db),
    user = Depends(require_permission("ver_reportes"))
):
    return obtener_prediccion_afluencia(db)