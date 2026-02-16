from sqlalchemy.orm import Session
from app.models.rol_permiso import RolPermiso

def asignar_permiso_a_rol(db: Session, id_rol: int, id_permiso: int):
    relacion = RolPermiso(id_rol=id_rol, id_permiso=id_permiso)
    db.add(relacion)
    db.commit()
    return {"msg": "Permiso asignado al rol"}

def quitar_permiso_de_rol(db: Session, id_rol: int, id_permiso: int):
    db.query(RolPermiso).filter_by(
        id_rol=id_rol,
        id_permiso=id_permiso
    ).delete()
    db.commit()
    return {"msg": "Permiso removido"}