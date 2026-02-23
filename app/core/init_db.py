from datetime import datetime
from sqlalchemy.orm import Session
from app.database.database import SessionLocal
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol
from app.models.permiso import Permiso
from app.models.rol_permiso import RolPermiso
from app.models.carrera import Carrera
from app.models.biblioteca import Biblioteca
from app.core.security import hash_password
from app.models.metodos_acceso import MetodoAcceso
from app.models.motivo import Motivo

def create_db():
    db: Session = SessionLocal()

    print("Verificando sistema...")

    biblioteca = db.query(Biblioteca).filter_by(
        nombre="Biblioteca Ing. Víctor Bravo Ahuja - Instituto Tecnológico de Oaxaca"
    ).first()

    if not biblioteca:
        db.add(Biblioteca(
            nombre="Biblioteca Ing. Víctor Bravo Ahuja - Instituto Tecnológico de Oaxaca",
            clave="BLIBIOTECAVBA",
            direccion="Av. Ing. Víctor Bravo Ahuja No. 125. Esq. Calzada Tecnológico, Centro, CP 68030, Oaxaca de Juárez, Oaxaca"
        ))
        db.commit()
        print("Biblioteca Central creada")

    print("Verificando métodos de acceso a la biblioteca...")
    metodos = [
        {"id": 1, "nombre": "Lector QR"},
        {"id": 2, "nombre": "Ingreso Manual"}
    ]
    for m in metodos:
        if not db.query(MetodoAcceso).filter_by(id_metodo_acceso=m["id"]).first():
            db.add(MetodoAcceso(id_metodo_acceso=m["id"], nombre=m["nombre"]))
    db.commit()

    print("Verificando motivos de control de acceso...")
    motivos = [
        {"id": 1, "nombre": "Usuario Inactivo", "descripcion": "El alumno está dado de baja o desactivado en el sistema."}
    ]
    for m in motivos:
        if not db.query(Motivo).filter_by(id_motivo=m["id"]).first():
            db.add(Motivo(id_motivo=m["id"], nombre=m["nombre"], descripcion=m["descripcion"]))
    db.commit()

    print("Verificando roles...")

    roles = ["admin", "personal", "alumno"]

    for nombre in roles:
        if not db.query(Rol).filter_by(nombre=nombre).first():
            db.add(Rol(nombre=nombre))
    db.commit()

    permisos_admin = [
        # Control de usuarios
        "crear_usuario","editar_usuario","eliminar_usuario","ver_usuarios",

        # Control de carreras
        "crear_carrera","editar_carrera","eliminar_carrera","ver_carreras",

        # Control de alumnos
        "crear_alumno","editar_alumno","eliminar_alumno","ver_alumnos",

        # Control de roles
        "crear_rol","editar_rol","eliminar_rol","ver_roles","asignar_roles","quitar_roles",

        # Control de permisos
        "crear_permiso","editar_permiso","eliminar_permiso","ver_permisos", "asignar_permisos","quitar_permisos",

        # Reportes
        "crear_reportes","editar_reportes","eliminar_reportes","ver_reportes",

        # Inventario
        "crear_material","editar_material","eliminar_material","ver_material",

        # Supervisión del sistema
        "ver_material_atrasado",
        "configurar_politicas_prestamo"
    ]

    permiso_personal = [
        #Control de prestamos(libros)
        "ver_material",
        "aprobar_prestamo",
        "prestar_material",
        "recibir_devolucion",
        "ver_reportes",

        #Control de asistencia
        "registrar_asistencia",
        "ver_asistencia",

        #Ver alumnos
        "ver_alumnos", 

        "ver_disponibilidad_material",
        "ver_historial_material"
    ]

    permiso_alumno = [
        "ver_material",
        "ver_disponibilidad_material",
        "reservar_material",
        "ver_mis_prestamos"
    ]
    

    todos = set(permisos_admin + permiso_personal + permiso_alumno)

    for nombre in todos:
        if not db.query(Permiso).filter_by(nombre=nombre).first():
            db.add(Permiso(nombre=nombre))
    db.commit()

    def asignar_permisos(nombre_rol, lista_permisos):
        rol = db.query(Rol).filter_by(nombre=nombre_rol).first()

        for permiso_nombre in lista_permisos:
            permiso = db.query(Permiso).filter_by(nombre=permiso_nombre).first()

            existe = db.query(RolPermiso).filter_by(
                id_rol=rol.id_rol,
                id_permiso=permiso.id_permiso
            ).first()

            if not existe:
                db.add(RolPermiso(
                    id_rol=rol.id_rol,
                    id_permiso=permiso.id_permiso
                ))

    asignar_permisos("admin", permisos_admin)
    asignar_permisos("personal", permiso_personal)
    asignar_permisos("alumno", permiso_alumno)

    db.commit()
    print("Permisos asignados correctamente")

    print("Verificando carreras...")

    carreras = [
        ("Ingeniería Civil", "ICIV"),
        ("Ingeniería Eléctrica", "IEL"),
        ("Ingeniería Electrónica", "IELE"),
        ("Ingeniería en Gestión Empresarial", "IGE"),
        ("Ingeniería Industrial", "IIND"),
        ("Ingeniería Mecánica", "IMEC"),
        ("Ingeniería Química", "IQUI"),
        ("Ingeniería en Sistemas Computacionales", "ISC"),
        ("Licenciatura en Administración", "LAD"),
    ]

    for nombre, codigo in carreras:
        existe = db.query(Carrera).filter(
            (Carrera.nombre == nombre) |
            (Carrera.codigo == codigo)
        ).first()

        if not existe:
            db.add(Carrera(
                nombre=nombre,
                codigo=codigo
            ))

    db.commit()
    print("Carreras registradas")

    persona = db.query(Persona).filter_by(
        correo="admin@itoaxaca.edu.mx"
    ).first()

    if not persona:
        persona = Persona(
            correo="admin@itoaxaca.edu.mx",
            nombre="Administrador",
            fecha_creacion=datetime.now()
        )
        db.add(persona)
        db.commit()
        db.refresh(persona)
        print("Persona admin creada")

    usuario = db.query(Usuario).filter_by(
        id_persona=persona.id_persona
    ).first()

    if not usuario:
        usuario = Usuario(
            id_persona=persona.id_persona,
            password=hash_password("admin123"),
            activo=True
        )
        db.add(usuario)
        db.commit()
        db.refresh(usuario)
        print("Usuario admin creado")

    roles_admin = ["admin", "personal"] 

    for nombre_rol in roles_admin:
        rol = db.query(Rol).filter_by(nombre=nombre_rol).first()

        existe = db.query(UsuarioRol).filter_by(
            id_usuario=usuario.id_usuario,
            id_rol=rol.id_rol
        ).first()

        if not existe:
            db.add(UsuarioRol(
                id_usuario=usuario.id_usuario,
                id_rol=rol.id_rol
            ))

    db.commit()

    print("Administrador listo con roles y permisos")
    db.close()