from app.models.carrera import Carrera

def get_all(db):
    return db.query(Carrera).all()

def get_by_id(db, id_carrera):
    return db.query(Carrera).filter_by(id_carrera=id_carrera).first()

def get_by_nombre(db, nombre):
    return db.query(Carrera).filter_by(nombre=nombre).first()

def create(db, nombre, codigo):
    carrera = Carrera(nombre=nombre, codigo=codigo)
    db.add(carrera)
    db.commit()
    db.refresh(carrera)
    return carrera

def update(db, carrera, nombre, codigo):
    carrera.nombre = nombre
    carrera.codigo = codigo
    db.commit()
    db.refresh(carrera)
    return carrera

def delete(db, carrera):
    db.delete(carrera)
    db.commit()