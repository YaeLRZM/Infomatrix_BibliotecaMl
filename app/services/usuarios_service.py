from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from datetime import date
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol

def obtener_usuarios_personal(db: Session):
    # Traemos Usuarios, Personas y Roles, EXCLUYENDO 'admin' y 'alumno'
    resultados = db.query(Usuario, Persona, Rol)\
        .join(Persona, Usuario.id_persona == Persona.id_persona)\
        .join(UsuarioRol, Usuario.id_usuario == UsuarioRol.id_usuario)\
        .join(Rol, UsuarioRol.id_rol == Rol.id_rol)\
        .filter(Rol.nombre.notin_(["admin", "alumno"]))\
        .all()

    lista_personal = []
    for usuario, persona, rol in resultados:
        lista_personal.append({
            "id_usuario": usuario.id_usuario,
            "nombre": persona.nombre,
            "correo": persona.correo,
            "rol": rol.nombre,
            "id_rol": rol.id_rol,
            "fecha_creacion": persona.fecha_creacion,
            "activo": usuario.activo
        })
    return lista_personal

def crear_usuario_personal(db: Session, data):
    # 1. Validar correo duplicado
    if db.query(Persona).filter(Persona.correo == data.correo).first():
        raise ValueError("El correo ya está registrado en el sistema")

    # 2. Medida de seguridad: Validar que no intenten crear un admin o alumno por aquí
    rol = db.query(Rol).filter(Rol.id_rol == data.id_rol).first()
    if not rol or rol.nombre in ["admin", "alumno"]:
        raise ValueError("Rol inválido o no permitido para el módulo de personal")

    # 3. Crear Persona (Se asigna la fecha de creación automáticamente)
    nueva_persona = Persona(
        correo=data.correo,
        nombre=data.nombre,
        fecha_creacion=date.today() 
    )
    db.add(nueva_persona)
    db.commit()
    db.refresh(nueva_persona)

    # 4. Crear Usuario
    nuevo_usuario = Usuario(
        id_persona=nueva_persona.id_persona,
        password=bcrypt.hash(data.password),
        activo=True
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)

    # 5. Asignar el Rol
    nuevo_usuario_rol = UsuarioRol(
        id_usuario=nuevo_usuario.id_usuario,
        id_rol=data.id_rol
    )
    db.add(nuevo_usuario_rol)
    db.commit()

    return {"msg": "Personal registrado correctamente"}

def actualizar_usuario_personal(db: Session, id_usuario: int, data):
    usuario = db.query(Usuario).filter(Usuario.id_usuario == id_usuario).first()
    if not usuario:
        raise ValueError("Usuario no encontrado")

    persona = db.query(Persona).filter(Persona.id_persona == usuario.id_persona).first()
    usuario_rol = db.query(UsuarioRol).filter(UsuarioRol.id_usuario == id_usuario).first()

    if data.nombre is not None:
        persona.nombre = data.nombre
        
    if data.correo is not None and data.correo != persona.correo:
        if db.query(Persona).filter(Persona.correo == data.correo).first():
            raise ValueError("El correo ya está en uso")
        persona.correo = data.correo

    if data.password and data.password.strip() != "":
        usuario.password = bcrypt.hash(data.password)

    if data.id_rol is not None:
        rol = db.query(Rol).filter(Rol.id_rol == data.id_rol).first()
        if not rol or rol.nombre in ["admin", "alumno"]:
            raise ValueError("No puedes asignar este rol")
        
        if usuario_rol:
            usuario_rol.id_rol = data.id_rol
        else:
            db.add(UsuarioRol(id_usuario=id_usuario, id_rol=data.id_rol))

    db.commit()
    return {"msg": "Datos actualizados correctamente"}

def cambiar_estado_usuario(db: Session, id_usuario: int):
    usuario = db.query(Usuario).filter(Usuario.id_usuario == id_usuario).first()
    if not usuario:
        raise ValueError("Usuario no encontrado")

    # Invertimos el estado (True a False, False a True)
    usuario.activo = not usuario.activo
    db.commit()

    estado_texto = "activado" if usuario.activo else "desactivado"
    return {"msg": f"Usuario {estado_texto} correctamente", "activo": usuario.activo}