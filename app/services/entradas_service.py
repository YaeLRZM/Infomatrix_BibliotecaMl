from sqlalchemy.orm import Session
from datetime import datetime
from app.models.entrada_biblioteca import EntradaBiblioteca
from app.models.alumno import Alumno
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.metodos_acceso import MetodoAcceso
from app.models.motivo import Motivo
from app.schemas.entrada_schema import EntradaCreate

def registrar_entrada(db: Session, data: EntradaCreate):
    # 1. Buscar al alumno por su número de control
    alumno = db.query(Alumno).filter(Alumno.num_control == data.num_control).first()
    
    if not alumno:
        raise ValueError(f"No se encontró ningún estudiante con el número de control: {data.num_control}")

    # 2. Verificar si su usuario está activo
    usuario = db.query(Usuario).filter(Usuario.id_persona == alumno.id_persona).first()
    
    acceso_valido = True
    id_motivo_final = data.id_motivo

    # Si el usuario está desactivado, el acceso es falso y le asignamos un motivo de rechazo
    if not usuario or not usuario.activo:
        acceso_valido = False
        # Buscamos un motivo de rechazo en la BD (Opcional, asumiendo que tienes uno llamado "Usuario Inactivo")
        motivo_inactivo = db.query(Motivo).filter(Motivo.nombre == "Usuario Inactivo").first()
        if motivo_inactivo:
            id_motivo_final = motivo_inactivo.id_motivo

    # 3. Generar la fecha y hora actual exacta
    fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 4. Crear el registro en la base de datos
    nueva_entrada = EntradaBiblioteca(
        id_biblioteca=1, # Se asigna por defecto a la biblioteca 1 como pediste
        id_motivo=id_motivo_final,
        id_alumno=alumno.id_alumno,
        id_metodo_acceso=data.id_metodo_acceso,
        fecha_hora_entrada=fecha_actual,
        Acceso_valido=acceso_valido
    )
    
    db.add(nueva_entrada)
    db.commit()
    db.refresh(nueva_entrada)

    # 5. Obtener el nombre para mostrarlo en el mensaje de éxito del Frontend
    persona = db.query(Persona).filter(Persona.id_persona == alumno.id_persona).first()

    return {
        "acceso_valido": acceso_valido,
        "alumno": persona.nombre,
        "num_control": alumno.num_control,
        "mensaje": "Acceso Concedido" if acceso_valido else "Acceso Denegado: Cuenta inactiva",
        "fecha_hora": fecha_actual
    }

def obtener_entradas(db: Session):
    # Traemos todo el historial cruzando las tablas para mostrar nombres en lugar de IDs
    resultados = db.query(EntradaBiblioteca, Alumno, Persona, MetodoAcceso, Motivo)\
        .join(Alumno, EntradaBiblioteca.id_alumno == Alumno.id_alumno)\
        .join(Persona, Alumno.id_persona == Persona.id_persona)\
        .join(MetodoAcceso, EntradaBiblioteca.id_metodo_acceso == MetodoAcceso.id_metodo_acceso)\
        .outerjoin(Motivo, EntradaBiblioteca.id_motivo == Motivo.id_motivo)\
        .order_by(EntradaBiblioteca.fecha_hora_entrada.desc())\
        .all()

    lista_entradas = []
    for entrada, alumno, persona, metodo, motivo in resultados:
        lista_entradas.append({
            "id_entrada": entrada.id_entrada,
            "num_control": alumno.num_control,
            "nombre_alumno": persona.nombre,
            "metodo_acceso": metodo.nombre,
            "motivo": motivo.nombre if motivo else "Acceso Regular",
            "fecha_hora_entrada": entrada.fecha_hora_entrada,
            "acceso_valido": entrada.Acceso_valido
        })
    
    return lista_entradas