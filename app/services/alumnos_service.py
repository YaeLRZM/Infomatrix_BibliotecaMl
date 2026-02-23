from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.alumno import Alumno
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol
from app.models.carrera import Carrera

def crear_alumno(db: Session, data):
    if db.query(Persona).filter_by(correo=data.correo).first():
        raise ValueError("El correo ya está registrado")
    
    if db.query(Alumno).filter_by(num_control=data.num_control).first():
        raise ValueError("El número de control ya está registrado")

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

    rol_alumno = db.query(Rol).filter_by(nombre="alumno").first()

    db.add(UsuarioRol(
        id_usuario=usuario.id_usuario,
        id_rol=rol_alumno.id_rol
    ))

    alumno = Alumno(
        id_persona=persona.id_persona,
        id_carrera=data.id_carrera,
        num_control=data.num_control,
        semestre=data.semestre
    )

    db.add(alumno)
    db.commit()

    return {"msg": "Alumno registrado correctamente"}

def obtener_alumnos(db: Session):
    resultados = db.query(Alumno, Persona, Usuario, Carrera)\
        .select_from(Alumno)\
        .join(Persona, Alumno.id_persona == Persona.id_persona)\
        .join(Usuario, Persona.id_persona == Usuario.id_persona)\
        .join(Carrera, Alumno.id_carrera == Carrera.id_carrera)\
        .all()

    lista_alumnos = []
    for alumno, persona, usuario, carrera in resultados:
        lista_alumnos.append({
            "id": alumno.id_alumno, 
            "nombre": persona.nombre,
            "correo": persona.correo,
            "id_carrera": alumno.id_carrera,
            "carrera": carrera.nombre, 
            "num_control": alumno.num_control,
            "semestre": alumno.semestre,
            "fecha_creacion": str(persona.fecha_creacion), 
            "activo": usuario.activo
        })
    
    return lista_alumnos

def obtener_alumno(db: Session, id_alumno: int):
    resultado = db.query(Alumno, Persona, Usuario, Carrera)\
        .join(Persona, Alumno.id_persona == Persona.id_persona)\
        .join(Usuario, Persona.id_persona == Usuario.id_persona)\
        .join(Carrera, Alumno.id_carrera == Carrera.id_carrera)\
        .filter(Alumno.id_alumno == id_alumno)\
        .first()

    if not resultado:
        raise ValueError("Alumno no encontrado")

    alumno, persona, usuario, carrera = resultado

    return {
        "id": alumno.id_alumno,
        "nombre": persona.nombre,
        "correo": persona.correo,
        "carrera": carrera.nombre,
        "num_control": alumno.num_control,
        "semestre": alumno.semestre,
        "fecha_creacion": str(persona.fecha_creacion),
        "activo": usuario.activo
    }

def actualizar_alumno(db: Session, id_alumno: int, data):
    alumno = db.query(Alumno).get(id_alumno)
    if not alumno:
        raise ValueError("Alumno no encontrado")

    persona = db.query(Persona).get(alumno.id_persona)
    usuario = db.query(Usuario).filter(Usuario.id_persona == persona.id_persona).first()

    if data.id_carrera is not None:
        alumno.id_carrera = data.id_carrera
    if data.num_control is not None:
        if data.num_control != alumno.num_control:
             existe = db.query(Alumno).filter_by(num_control=data.num_control).first()
             if existe:
                 raise ValueError("El número de control ya está registrado")
        alumno.num_control = data.num_control
    if data.semestre is not None:
        alumno.semestre = data.semestre

    if data.nombre is not None:
        persona.nombre = data.nombre
    if data.correo is not None:
        persona.correo = data.correo

    if hasattr(data, 'password') and data.password:
        usuario.password = bcrypt.hash(data.password)

    db.commit()
    
    db.refresh(alumno)
    db.refresh(persona)
    
    carrera_nombre = db.query(Carrera.nombre).filter(Carrera.id_carrera == alumno.id_carrera).scalar()

    return {
        "id": alumno.id_alumno,
        "nombre": persona.nombre,
        "correo": persona.correo,
        "carrera": carrera_nombre,
        "num_control": alumno.num_control,
        "semestre": alumno.semestre,
        "fecha_creacion": str(persona.fecha_creacion),
        "activo": usuario.activo
    }

def cambiar_estado_alumno(db: Session, id_alumno: int):
    alumno = db.query(Alumno).get(id_alumno)
    if not alumno:
        raise ValueError("Alumno no encontrado")

    usuario = db.query(Usuario).filter(Usuario.id_persona == alumno.id_persona).first()
    if not usuario:
        raise ValueError("Usuario asociado no encontrado")

    usuario.activo = not usuario.activo 
    
    db.commit()
    
    estado_texto = "activado" if usuario.activo else "desactivado"
    return {"msg": f"Alumno {estado_texto} correctamente", "activo": usuario.activo}