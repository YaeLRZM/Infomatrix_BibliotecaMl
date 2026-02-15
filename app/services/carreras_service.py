from app.crud.carreras_crud import *

def obtener_carreras(db):
    return get_all(db)

def crear_carrera(db, nombre, codigo):
    if get_by_nombre(db, nombre):
        raise ValueError("La carrera ya existe")
    return create(db, nombre, codigo)

def actualizar_carrera(db, id_carrera, nombre, codigo):
    carrera = get_by_id(db, id_carrera)
    if not carrera:
        raise ValueError("Carrera no encontrada")

    return update(db, carrera, nombre, codigo)

def eliminar_carrera(db, id_carrera):
    carrera = get_by_id(db, id_carrera)
    if not carrera:
        raise ValueError("Carrera no encontrada")

    delete(db, carrera)
    return {"msg": "Carrera eliminada"}