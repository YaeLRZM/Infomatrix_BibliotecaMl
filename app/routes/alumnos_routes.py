from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from app.database.database import get_db
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.alumno import Alumno
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol
from app.schemas.alumno_schema import AlumnoCreate

router = APIRouter(prefix="/alumnos", tags=["Alumnos"])

@router.post("/registro")
def registrar_alumno(data: AlumnoCreate, db: Session = Depends(get_db)):

    persona_existente = db.query(Persona).filter(Persona.correo == data.correo).first() 
    if persona_existente:
        raise HTTPException(400, "El correo ya está registrado")

    persona = Persona(
        correo=data.correo,
        nombre=data.nombre,
        fecha_creacion=data.fecha_creacion
    )
    db.add(persona)
    db.commit()
    db.refresh(persona)

    usuario = Usuario(
        id_persona=persona.id_persona,
        password=bcrypt.hash(data.password),
        activo=True
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    rol_alumno = db.query(Rol).filter(Rol.nombre == "alumno").first()

    usuario_rol = UsuarioRol(
        id_usuario=usuario.id_usuario,
        id_rol=rol_alumno.id_rol
    )
    db.add(usuario_rol)

    alumno = Alumno(
        id_persona=persona.id_persona,
        id_carrera=data.id_carrera,
        num_control=data.num_control,
        semestre=data.semestre
    )
    db.add(alumno)

    db.commit()

    return {"mensaje": "Alumno registrado correctamente"}