from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.database.database import engine
from app.database.base import Base
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.alumno import Alumno
from app.models.carrera import Carrera
from app.models.rol import Rol
from app.models.permiso import Permiso
from app.models.usuario_rol import UsuarioRol
from app.models.rol_permiso import RolPermiso
from app.models.libro import Libro, Editorial, Clasificacion
from app.models.prestamo import Prestamo
from app.models.autor import Autor
from app.models.keyword import Keyword
from app.models.biblioteca import Biblioteca
from app.models.motivo import Motivo
from app.models.metodos_acceso import MetodoAcceso
from app.models.entrada_biblioteca import EntradaBiblioteca
from app.models.preferencia_usuario import PreferenciaUsuario
from app.models.score_libro import ScoreLibro
from app.models.entrenamiento_ml import EntrenabilidadML

from app.core.init_db import create_db
from app.core.scheduler import iniciar_scheduler, detener_scheduler
from app.routes import usuarios_routes
from app.routes import alumnos_routes
from app.routes import carreras_routes
from app.routes import auth_routes
from app.routes import rol_routes
from app.routes import usuario_roles_route
from app.routes import roles_permisos_routes
from app.routes import permisos_routes
from app.routes import entradas_routes
from app.routes import reportes_routes
from app.routes import recommendations_routes

app = FastAPI(title="Infomatrix API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],     
    allow_credentials=True,
    allow_methods=["*"],    
    allow_headers=["*"],      
)

app.include_router(usuarios_routes.router)
app.include_router(alumnos_routes.router)
app.include_router(rol_routes.router)
app.include_router(carreras_routes.router)
app.include_router(auth_routes.router)
app.include_router(usuario_roles_route.router)
app.include_router(roles_permisos_routes.router)
app.include_router(permisos_routes.router)
app.include_router(entradas_routes.router)
app.include_router(reportes_routes.router)
app.include_router(recommendations_routes.router)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    create_db()
    print("Base de datos creada y administrador inicializado")
    
    # Iniciar scheduler de entrenamiento ML automático
    iniciar_scheduler()
    print("Scheduler de ML iniciado - Entrenamiento cada 24 horas")


@app.on_event("shutdown")
def shutdown():
    """Detener scheduler al apagar la aplicación"""
    detener_scheduler()
    print("Scheduler detenido")

@app.get("/")
def root():
    return {"message": "Api funcionando correctamente"}

@app.get("/test_db")
def test_db():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        return {"database_response": result.scalar()}