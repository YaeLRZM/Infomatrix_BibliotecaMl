"""
Configuración centralizada de Logging
Configura logging a archivo y console para todo el sistema
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# Preferir directorio local si /var/log no es accesible
LOG_DIR = os.path.join(os.path.dirname(__file__), '../../logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "biblioteca_ml.log")


def configurar_logging(name: str = None) -> logging.Logger:
    """
    Configura logging para un módulo específico.
    
    Args:
        name: nombre del módulo/logger (default: __name__)
        
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # Configurar nivel
        logger.setLevel(logging.DEBUG)
        
        # Formato
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler de archivo (Rotating)
        try:
            file_handler = RotatingFileHandler(
                LOG_FILE,
                maxBytes=10 * 1024 * 1024,  # 10 MB
                backupCount=5
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            print(f"Advertencia: No se pudo crear handler de archivo: {e}")
        
        # Handler de consola
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Obtiene un logger preconfigurado.
    
    Args:
        name: nombre del módulo
        
    Returns:
        Logger
    """
    return logging.getLogger(name)


# Configurar logging global al importar este módulo
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
