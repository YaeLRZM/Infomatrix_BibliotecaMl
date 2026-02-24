# normalizacion_catalogo.py
"""
Módulo para la normalización y limpieza del catálogo de libros
Estructura original: ficha_no, titulo, autor, editorial, tipo, isbn/issn, 
clasificacion, fecha1, ejemplares, fechaingreso
"""

import pandas as pd
import re
import numpy as np
from datetime import datetime
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NormalizadorCatalogo:
    """
    Clase para normalizar el catálogo de libros de la biblioteca
    """
    
    def __init__(self, ruta_archivo=None, df=None):
        """
        Inicializar con ruta de archivo o dataframe existente
        """
        if ruta_archivo:
            self.df = pd.read_csv(ruta_archivo, encoding='latin-1')  # Probar encoding
        elif df is not None:
            self.df = df.copy()
        else:
            raise ValueError("Debe proporcionar ruta_archivo o df")
        
        # Mapeo de tipos
        self.mapeo_tipos = {
            'L': 'Libro',
            'T': 'Tesis',
            'R': 'Revista',
            'RE': 'Revista',
            'A': 'Audio',
            'V': 'Video',
            'DVD': 'DVD',
            'CD': 'CD-ROM',
            'M': 'Mapa',
            'F': 'Folleto'
        }
        
        # Rangos de clasificación Dewey
        self.dewey_categorias = {
            '000': 'Generalidades',
            '100': 'Filosofía y psicología',
            '200': 'Religión',
            '300': 'Ciencias sociales',
            '400': 'Lenguas',
            '500': 'Ciencias naturales y matemáticas',
            '600': 'Tecnología (Ciencias aplicadas)',
            '610': 'Medicina',
            '620': 'Ingeniería',
            '630': 'Agricultura',
            '640': 'Economía doméstica',
            '650': 'Administración',
            '660': 'Ingeniería química',
            '670': 'Manufactura',
            '680': 'Manufactura para usos específicos',
            '690': 'Construcción',
            '700': 'Artes',
            '800': 'Literatura',
            '900': 'Geografía e historia'
        }
        
        logger.info(f"Catalogo cargado: {len(self.df)} registros")
        logger.info(f"Columnas disponibles: {self.df.columns.tolist()}")
    
    def limpiar_titulos(self):
        """
        Extraer y limpiar títulos de libros
        """
        logger.info("Limpiando títulos...")
        
        def extraer_titulo(row):
            titulo_original = str(row['titulo']) if pd.notna(row['titulo']) else ''
            
            # Caso 1: Título vacío o NaN
            if not titulo_original or titulo_original.strip() == '':
                # Intentar extraer de otros campos
                if pd.notna(row['clasificacion']):
                    return f"Libro sin título - {row['clasificacion'][:30]}"
                else:
                    return f"Libro sin título - Ficha {row['ficha_no']}"
            
            # Caso 2: Título entre comillas (ej: "CADENAS PRODUCTIVAS...")
            if titulo_original.startswith('"') and titulo_original.endswith('"'):
                return titulo_original.strip('"').strip()
            
            # Caso 3: Título en mayúsculas (probablemente correcto)
            if titulo_original.isupper() and len(titulo_original) > 10:
                return titulo_original.title()
            
            # Caso 4: Título mezclado con autor o editorial
            # Ejemplo: "LEVI, ENZO" en campo título pero es autor
            if ',' in titulo_original and titulo_original.count(',') == 1:
                # Si parece nombre de autor (Apellido, Nombre)
                if re.match(r'^[A-ZÁÉÍÓÚÑ]+,?\s*[A-ZÁÉÍÓÚÑ\s]+$', titulo_original):
                    return f"Título no disponible - Autor: {titulo_original}"
            
            # Caso 5: Título con información adicional entre paréntesis
            titulo_limpio = re.sub(r'\([^)]*\)', '', titulo_original)
            
            return titulo_limpio.strip()
        
        self.df['titulo_limpio'] = self.df.apply(extraer_titulo, axis=1)
        
        # Estadísticas
        titulos_vacios = (self.df['titulo_limpio'] == '').sum()
        logger.info(f"Títulos limpiados. Vacíos después de limpieza: {titulos_vacios}")
        
        return self
    
    def parsear_clasificacion(self):
        """
        Parsear la clasificación Dewey que tiene formato: "620.106-NARANJA L664m"
        """
        logger.info("Parseando clasificaciones Dewey...")
        
        def parsear(clasif):
            if pd.isna(clasif) or clasif == '':
                return pd.Series([None, None, None, None])
            
            clasif = str(clasif).strip()
            
            # Patrón: [número Dewey]-[COLOR] [CUTTER]
            patron = r'^(\d+(?:\.\d+)?)-?([A-Z]+)?\s*([A-Z]\d+[a-z]?)?'
            
            match = re.match(patron, clasif)
            if match:
                dewey = match.group(1)
                color = match.group(2)
                cutter = match.group(3)
                
                # Extraer categoría principal (primeros 3 dígitos)
                categoria_principal = dewey[:3] if dewey and len(dewey) >= 3 else None
                
                return pd.Series([dewey, color, cutter, categoria_principal])
            else:
                # Si no coincide con patrón, intentar extraer solo números
                numeros = re.findall(r'\d+(?:\.\d+)?', clasif)
                dewey = numeros[0] if numeros else None
                categoria_principal = dewey[:3] if dewey and len(dewey) >= 3 else None
                
                return pd.Series([dewey, None, None, categoria_principal])
        
        # Aplicar parseo
        self.df[['clasificacion_dewey', 'color_etiqueta', 'cutter', 'categoria_principal']] = \
            self.df['clasificacion'].apply(parsear)
        
        # Agregar nombre de categoría
        self.df['categoria_nombre'] = self.df['categoria_principal'].map(
            self.dewey_categorias
        ).fillna('Otra categoría')
        
        logger.info(f"Categorías Dewey únicas: {self.df['categoria_principal'].nunique()}")
        
        return self
    
    def normalizar_autores(self):
        """
        Normalizar nombres de autores
        """
        logger.info("Normalizando autores...")
        
        def normalizar_autor(autor):
            if pd.isna(autor) or autor == '':
                return 'Autor desconocido'
            
            autor = str(autor).strip()
            
            # Quitar números y caracteres especiales al inicio/fin
            autor = re.sub(r'^\d+\s*', '', autor)
            
            # Caso: "LEVI, ENZO" (formato Apellido, Nombre)
            if ',' in autor:
                partes = autor.split(',', 1)
                apellido = partes[0].strip()
                nombre = partes[1].strip() if len(partes) > 1 else ''
                
                if nombre:
                    return f"{nombre} {apellido}"
                else:
                    return apellido
            
            # Caso: nombres en mayúsculas (probablemente correctos)
            if autor.isupper() and len(autor) > 5:
                return autor.title()
            
            return autor
        
        self.df['autor_normalizado'] = self.df['autor'].apply(normalizar_autor)
        
        # Identificar autores principales (top 50)
        top_autores = self.df['autor_normalizado'].value_counts().head(50).index
        self.df['autor_es_top'] = self.df['autor_normalizado'].isin(top_autores)
        
        logger.info(f"Autores únicos: {self.df['autor_normalizado'].nunique()}")
        
        return self
    
    def normalizar_editoriales(self):
        """
        Normalizar nombres de editoriales
        """
        logger.info("Normalizando editoriales...")
        
        def normalizar_editorial(edit):
            if pd.isna(edit) or edit == '':
                return 'Editorial desconocida'
            
            edit = str(edit).strip()
            
            # Normalizar casos comunes
            edit = edit.upper()
            
            # Reemplazar abreviaturas comunes
            reemplazos = {
                'MCGRAW': 'McGraw-Hill',
                'MC GRAW': 'McGraw-Hill',
                'MC GRAW-HILL': 'McGraw-Hill',
                'MCGRAW-HILL': 'McGraw-Hill',
                'FAC. DE ING. U.N.A.M.': 'Facultad de Ingeniería UNAM',
                'FAC. DE ING': 'Facultad de Ingeniería',
                'U.N.A.M.': 'UNAM',
                'UNAM': 'UNAM',
                'MEXICO': 'México',
                'MX': 'México'
            }
            
            for abrev, completo in reemplazos.items():
                if abrev in edit:
                    edit = edit.replace(abrev, completo)
            
            return edit.title()
        
        self.df['editorial_normalizada'] = self.df['editorial'].apply(normalizar_editorial)
        
        # Identificar editoriales principales (top 20)
        top_editoriales = self.df['editorial_normalizada'].value_counts().head(20).index
        self.df['editorial_es_top'] = self.df['editorial_normalizada'].isin(top_editoriales)
        
        logger.info(f"Editoriales únicas: {self.df['editorial_normalizada'].nunique()}")
        
        return self
    
    def extraer_año_publicacion(self):
        """
        Extraer año de publicación de fecha1 y fechaingreso
        """
        logger.info("Extrayendo años de publicación...")
        
        def extraer_año_fecha1(fecha):
            if pd.isna(fecha):
                return None
            
            fecha_str = str(fecha).strip()
            
            # Patrón: buscar año de 4 dígitos
            años = re.findall(r'\b(19|20)\d{2}\b', fecha_str)
            if años:
                return int(años[0])
            
            # Si es solo un número de 4 dígitos
            if re.match(r'^\d{4}$', fecha_str):
                return int(fecha_str)
            
            return None
        
        def extraer_año_fechaingreso(fecha):
            if pd.isna(fecha):
                return None
            
            # Formato: "10/06/2010 11:41:46 a. m."
            try:
                # Intentar parsear fecha
                if isinstance(fecha, str):
                    # Extraer fecha antes del espacio
                    fecha_sola = fecha.split()[0]
                    dia, mes, año = fecha_sola.split('/')
                    return int(año)
            except:
                pass
            
            return None
        
        # Aplicar extracción
        self.df['año_fecha1'] = self.df['fecha1'].apply(extraer_año_fecha1)
        self.df['año_ingreso'] = self.df['fechaingreso'].apply(extraer_año_fechaingreso)
        
        # Usar año_fecha1 si existe, sino año_ingreso
        self.df['año_publicacion'] = self.df['año_fecha1'].fillna(self.df['año_ingreso'])
        
        # Crear década
        self.df['decada'] = (self.df['año_publicacion'] // 10 * 10).astype('Int64')
        
        # Estadísticas
        años_validos = self.df['año_publicacion'].notna().sum()
        logger.info(f"Años extraídos: {años_validos} de {len(self.df)} registros")
        
        return self
    
    def normalizar_tipo_material(self):
        """
        Normalizar tipo de material
        """
        logger.info("Normalizando tipos de material...")
        
        self.df['tipo_material'] = self.df['tipo'].map(self.mapeo_tipos).fillna('Otro')
        
        logger.info(f"Distribución de tipos:\n{self.df['tipo_material'].value_counts()}")
        
        return self
    
    def limpiar_isbn(self):
        """
        Limpiar y normalizar ISBN/ISSN
        """
        logger.info("Limpiando ISBN/ISSN...")
        
        def normalizar_isbn(isbn):
            if pd.isna(isbn) or isbn == '':
                return None
            
            isbn = str(isbn).strip()
            
            # Quitar caracteres no deseados (solo dejar dígitos y X)
            isbn_limpio = re.sub(r'[^\dXx]', '', isbn)
            
            if len(isbn_limpio) in [10, 13]:
                return isbn_limpio
            elif len(isbn_limpio) == 9 and isbn_limpio.isdigit():
                # Posible ISBN-10 sin dígito verificador
                return None
            else:
                return None
        
        self.df['isbn_normalizado'] = self.df['isbn/issn'].apply(normalizar_isbn)
        self.df['tiene_isbn'] = self.df['isbn_normalizado'].notna()
        
        logger.info(f"Libros con ISBN válido: {self.df['tiene_isbn'].sum()}")
        
        return self
    
    def calcular_disponibilidad(self):
        """
        Calcular disponibilidad actual basada en ejemplares
        """
        logger.info("Calculando disponibilidad...")
        
        # Asegurar que ejemplares sea numérico
        self.df['ejemplares'] = pd.to_numeric(self.df['ejemplares'], errors='coerce').fillna(0)
        
        self.df['disponible'] = self.df['ejemplares'] > 0
        
        logger.info(f"Libros disponibles: {self.df['disponible'].sum()} de {len(self.df)}")
        
        return self
    
    def generar_features_adicionales(self):
        """
        Generar características adicionales útiles para ML
        """
        logger.info("Generando features adicionales...")
        
        # Longitud del título (posible indicador de tipo de libro)
        self.df['longitud_titulo'] = self.df['titulo_limpio'].str.len()
        
        # Título tiene números (posible libro técnico)
        self.df['titulo_con_numeros'] = self.df['titulo_limpio'].str.contains(r'\d').fillna(False)
        
        # Título tiene caracteres especiales
        self.df['titulo_con_especiales'] = self.df['titulo_limpio'].str.contains(r'[^a-zA-ZáéíóúñÑ\s]').fillna(False)
        
        # Antigüedad (años desde publicación)
        año_actual = datetime.now().year
        self.df['antiguedad'] = año_actual - self.df['año_publicacion'].fillna(año_actual)
        
        # Categoría de antigüedad
        def categoria_antiguedad(años):
            if pd.isna(años):
                return 'desconocida'
            if años < 5:
                return 'reciente'
            elif años < 15:
                return 'moderno'
            elif años < 30:
                return 'clásico'
            else:
                return 'histórico'
        
        self.df['categoria_antiguedad'] = self.df['antiguedad'].apply(categoria_antiguedad)
        
        return self
    
    def validar_calidad(self):
        """
        Validar calidad de la normalización
        """
        logger.info("=== REPORTE DE CALIDAD DE NORMALIZACIÓN ===")
        
        metricas = {
            'total_registros': len(self.df),
            'titulos_vacios': (self.df['titulo_limpio'] == '').sum(),
            'autores_desconocidos': (self.df['autor_normalizado'] == 'Autor desconocido').sum(),
            'editoriales_desconocidas': (self.df['editorial_normalizada'] == 'Editorial desconocida').sum(),
            'sin_clasificacion': self.df['clasificacion_dewey'].isna().sum(),
            'con_isbn': self.df['tiene_isbn'].sum(),
            'con_año': self.df['año_publicacion'].notna().sum(),
            'disponibles': self.df['disponible'].sum()
        }
        
        # Mostrar métricas
        for k, v in metricas.items():
            porcentaje = (v / len(self.df)) * 100 if k != 'total_registros' else 100
            logger.info(f"{k}: {v} ({porcentaje:.1f}%)")
        
        # Ejemplos de problemas
        logger.info("\nEjemplos de títulos problemáticos:")
        problemas = self.df[self.df['titulo_limpio'].str.contains('sin título', na=False)]
        for _, row in problemas.head(5).iterrows():
            logger.info(f"  Ficha {row['ficha_no']}: {row['titulo']} -> {row['titulo_limpio']}")
        
        return metricas
    
    def guardar_resultados(self, ruta_salida):
        """
        Guardar catálogo normalizado
        """
        # Seleccionar columnas relevantes
        columnas_finales = [
            'ficha_no', 'titulo_limpio', 'autor_normalizado', 'editorial_normalizada',
            'tipo_material', 'isbn_normalizado', 'clasificacion_dewey', 'color_etiqueta',
            'cutter', 'categoria_principal', 'categoria_nombre', 'año_publicacion',
            'decada', 'ejemplares', 'disponible', 'antiguedad', 'categoria_antiguedad',
            'longitud_titulo', 'titulo_con_numeros', 'titulo_con_especiales',
            'autor_es_top', 'editorial_es_top', 'tiene_isbn'
        ]
        
        # Asegurar que todas las columnas existen
        columnas_existentes = [c for c in columnas_finales if c in self.df.columns]
        
        df_guardar = self.df[columnas_existentes].copy()
        df_guardar.to_csv(ruta_salida, index=False, encoding='utf-8')
        
        logger.info(f"Catálogo normalizado guardado en: {ruta_salida}")
        logger.info(f"Columnas guardadas: {len(columnas_existentes)}")
        
        return df_guardar
    
    def ejecutar_pipeline_completo(self, ruta_salida='catalogo_normalizado.csv'):
        """
        Ejecutar todo el pipeline de normalización
        """
        logger.info("="*50)
        logger.info("INICIANDO PIPELINE DE NORMALIZACIÓN")
        logger.info("="*50)
        
        self.limpiar_titulos()
        self.parsear_clasificacion()
        self.normalizar_autores()
        self.normalizar_editoriales()
        self.extraer_año_publicacion()
        self.normalizar_tipo_material()
        self.limpiar_isbn()
        self.calcular_disponibilidad()
        self.generar_features_adicionales()
        
        metricas = self.validar_calidad()
        df_guardado = self.guardar_resultados(ruta_salida)
        
        logger.info("="*50)
        logger.info("PIPELINE COMPLETADO EXITOSAMENTE")
        logger.info("="*50)
        
        return df_guardado, metricas


# Ejemplo de uso
if __name__ == "__main__":
    # Ruta a tu archivo CSV
    RUTA_CATALOGO = "libros.csv"  # Cambia por tu ruta real
    
    # Crear normalizador y ejecutar pipeline
    normalizador = NormalizadorCatalogo(ruta_archivo=RUTA_CATALOGO)
    df_normalizado, metricas = normalizador.ejecutar_pipeline_completo(
        ruta_salida="catalogo_biblioteca_normalizado.csv"
    )
    
    # Mostrar primeras filas del resultado
    print("\nPrimeras 10 filas del catálogo normalizado:")
    print(df_normalizado.head(10))
    
    # Mostrar distribución de categorías
    print("\nDistribución por categoría Dewey:")
    print(df_normalizado['categoria_nombre'].value_counts().head(10))
    
    # Mostrar libros más antiguos y más nuevos
    print("\nLibros más antiguos:")
    print(df_normalizado.nsmallest(5, 'año_publicacion')[
        ['titulo_limpio', 'autor_normalizado', 'año_publicacion']
    ])
    
    print("\nLibros más recientes:")
    print(df_normalizado.nlargest(5, 'año_publicacion')[
        ['titulo_limpio', 'autor_normalizado', 'año_publicacion']
    ])