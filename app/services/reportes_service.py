from sqlalchemy.orm import Session
from sqlalchemy import func
import io
import csv
from fastapi.responses import StreamingResponse
from app.models.entrada_biblioteca import EntradaBiblioteca
from app.models.alumno import Alumno
from app.models.persona import Persona
from app.models.carrera import Carrera
from app.models.metodos_acceso import MetodoAcceso
from app.models.motivo import Motivo
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor

def obtener_datos_dashboard(db: Session, fecha_inicio: str = None, fecha_fin: str = None):
    query = db.query(EntradaBiblioteca)

    if fecha_inicio:
        query = query.filter(EntradaBiblioteca.fecha_hora_entrada >= f"{fecha_inicio} 00:00:00")
    if fecha_fin:
        query = query.filter(EntradaBiblioteca.fecha_hora_entrada <= f"{fecha_fin} 23:59:59")

    total_visitas = query.count()
    accesos_denegados = query.filter(EntradaBiblioteca.Acceso_valido == False).count()
    
    visitas_por_carrera = db.query(
        Carrera.nombre.label("nombre"),
        func.count(EntradaBiblioteca.id_entrada).label("valor")
    ).join(Alumno, EntradaBiblioteca.id_alumno == Alumno.id_alumno)\
     .join(Carrera, Alumno.id_carrera == Carrera.id_carrera)\
     .group_by(Carrera.nombre).all()

    visitas_por_dia = db.query(
        func.substring(EntradaBiblioteca.fecha_hora_entrada, 1, 10).label("fecha"),
        func.count(EntradaBiblioteca.id_entrada).label("total")
    ).group_by(func.substring(EntradaBiblioteca.fecha_hora_entrada, 1, 10))\
     .order_by(func.substring(EntradaBiblioteca.fecha_hora_entrada, 1, 10)).all()

    return {
        "kpis": {
            "total_visitas": total_visitas,
            "accesos_denegados": accesos_denegados,
            "tasa_aprobacion": round(((total_visitas - accesos_denegados) / total_visitas * 100), 1) if total_visitas > 0 else 0
        },
        "grafica_carreras": [{"name": c.nombre, "value": c.valor} for c in visitas_por_carrera],
        "grafica_dias": [{"fecha": d.fecha, "visitas": d.total} for d in visitas_por_dia]
    }

def generar_reporte_csv(db: Session, fecha_inicio: str = None, fecha_fin: str = None):
    resultados = db.query(EntradaBiblioteca, Alumno, Persona, Carrera, MetodoAcceso, Motivo)\
        .join(Alumno, EntradaBiblioteca.id_alumno == Alumno.id_alumno)\
        .join(Persona, Alumno.id_persona == Persona.id_persona)\
        .join(Carrera, Alumno.id_carrera == Carrera.id_carrera)\
        .join(MetodoAcceso, EntradaBiblioteca.id_metodo_acceso == MetodoAcceso.id_metodo_acceso)\
        .outerjoin(Motivo, EntradaBiblioteca.id_motivo == Motivo.id_motivo)\
        .order_by(EntradaBiblioteca.fecha_hora_entrada.desc())

    if fecha_inicio:
        resultados = resultados.filter(EntradaBiblioteca.fecha_hora_entrada >= f"{fecha_inicio} 00:00:00")
    if fecha_fin:
        resultados = resultados.filter(EntradaBiblioteca.fecha_hora_entrada <= f"{fecha_fin} 23:59:59")
    
    entradas = resultados.all()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
    
    writer.writerow(['ID Entrada', 'Fecha y Hora', 'No. Control', 'Nombre Alumno', 'Carrera', 'Método Acceso', 'Estado', 'Motivo'])

    for entrada, alumno, persona, carrera, metodo, motivo in entradas:
        writer.writerow([
            entrada.id_entrada,
            entrada.fecha_hora_entrada,
            alumno.num_control,
            persona.nombre,
            carrera.nombre,
            metodo.nombre,
            "PERMITIDO" if entrada.Acceso_valido else "DENEGADO",
            motivo.nombre if motivo else "Acceso Regular"
        ])

    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=Reporte_Biblioteca_{fecha_inicio or 'Todo'}.csv"}
    )

def obtener_prediccion_afluencia(db: Session):
    entradas = db.query(EntradaBiblioteca.fecha_hora_entrada).all()
    
    if len(entradas) < 15:
        return {
            "mensaje": "Se requieren al menos 15 registros históricos para que la IA comience a predecir.",
            "prediccion": []
        }
        
    df = pd.DataFrame([e[0] for e in entradas], columns=['fecha_hora'])
    df['fecha_hora'] = pd.to_datetime(df['fecha_hora'])
    
    df['fecha_dia'] = df['fecha_hora'].dt.date
    df['dia_semana'] = df['fecha_hora'].dt.dayofweek 
    df['hora'] = df['fecha_hora'].dt.hour
    
    resumen = df.groupby(['fecha_dia', 'dia_semana', 'hora']).size().reset_index(name='visitas')
    
    X = resumen[['dia_semana', 'hora']]
    y = resumen['visitas']
    
    modelo = RandomForestRegressor(n_estimators=50, random_state=42)
    modelo.fit(X.values, y.values) 
    
    manana = datetime.now() + timedelta(days=1)
    dia_semana_manana = manana.weekday()
    
    horas_biblioteca = list(range(7, 21)) 
    predicciones = []
    
    for h in horas_biblioteca:
        visitas_estimadas = modelo.predict([[dia_semana_manana, h]])[0]
        
        hora_texto = f"{h}:00" if h >= 10 else f"0{h}:00"
        predicciones.append({
            "hora": hora_texto,
            "estimado": round(visitas_estimadas)
        })
        
    return {
        "mensaje": f"Pronóstico de Afluencia para Mañana ({manana.strftime('%d/%m/%Y')})",
        "prediccion": predicciones
    }