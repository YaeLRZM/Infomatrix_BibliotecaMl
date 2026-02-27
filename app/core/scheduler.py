"""
Configuración de tareas automáticas y scheduler de entrenamiento ML
Usa APScheduler para ejecutar entrenamiento cada 24 horas
"""

import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import sessionmaker
from app.database.database import engine
from app.ml.training import entrenar_modelo_completo

# Configurar logging
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Variable global para almacenar el scheduler
scheduler = BackgroundScheduler()


def entrenar_modelo_task():
    """
    Tarea programada que ejecuta el entrenamiento del modelo.
    Se ejecuta sin parámetros, usando la sessión del engine.
    """
    try:
        logger.info("=" * 60)
        logger.info("INICIANDO TAREA PROGRAMADA: ENTRENAMIENTO ML")
        logger.info(f"Timestamp: {datetime.now().isoformat()}")
        logger.info("=" * 60)
        
        # Crear sesión
        Session = sessionmaker(bind=engine)
        session = Session()
        
        try:
            # Ejecutar entrenamiento
            resultado = entrenar_modelo_completo(session, verbose=True)
            
            logger.info("=" * 60)
            logger.info(f"RESULTADO: {resultado['estado'].upper()}")
            logger.info(f"Usuarios procesados: {resultado.get('usuarios_procesados', 0)}")
            logger.info(f"Scores generados: {resultado.get('scores_generados', 0)}")
            logger.info(f"Libros procesados: {resultado.get('libros_procesados', 0)}")
            logger.info("=" * 60)
            
        finally:
            session.close()
            
    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"ERROR EN TAREA ENTRENAMIENTO: {type(e).__name__}")
        logger.error(f"Mensaje: {str(e)}")
        logger.error("=" * 60)
        import traceback
        logger.error(traceback.format_exc())


def iniciar_scheduler():
    """
    Inicia el scheduler de tareas automáticas.
    Se debe llamar en startup de FastAPI.
    
    Configura:
    - Entrenamiento diario a las 00:00 (medianoche)
    """
    
    if scheduler.running:
        logger.warning("Scheduler ya está ejecutándose")
        return
    
    try:
        # Agregar trabajo de entrenamiento cada día a las 00:00
        scheduler.add_job(
            entrenar_modelo_task,
            trigger=CronTrigger(hour=0, minute=0),  # Cada día a medianoche
            id='entrenar_modelo_diario',
            name='Entrenamiento diario del modelo ML',
            replace_existing=True,
            max_instances=1  # Solo una ejecución a la vez
        )
        
        # Iniciar scheduler
        scheduler.start()
        
        logger.info("=" * 60)
        logger.info("✓ SCHEDULER INICIADO CORRECTAMENTE")
        logger.info("  Tarea configurada:")
        logger.info("    - Nombre: Entrenamiento ML Diario")
        logger.info("    - Horario: 00:00 (medianoche) cada día")
        logger.info("    - Próxima ejecución será a medianoche")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Error iniciando scheduler: {str(e)}")
        raise


def detener_scheduler():
    """
    Detiene el scheduler de tareas automáticas.
    Se puede llamar en shutdown de FastAPI.
    """
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler detenido correctamente")


def obtener_siguiente_entrenamiento() -> datetime:
    """
    Calcula la fecha/hora del próximo entrenamiento programado.
    
    Returns:
        datetime del próximo entrenamiento
    """
    if not scheduler.running:
        return None
    
    job = scheduler.get_job('entrenar_modelo_diario')
    if job and job.next_run_time:
        return job.next_run_time
    
    # Si no hay scheduled, devolver medianoche de hoy
    ahora = datetime.now()
    medianoche = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
    
    if ahora > medianoche:
        # Si ya pasó medianoche, será mañana a medianoche
        medianoche = medianoche + timedelta(days=1)
    
    return medianoche
