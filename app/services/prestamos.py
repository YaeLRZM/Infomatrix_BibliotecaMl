import pandas as pd
import numpy as np
from scipy.sparse import csr_matrix, lil_matrix
from collections import defaultdict
import warnings 
warnings.filterwarnings('ignore')

def construir_matriz_prestamos_mejorada(df_prestamos, df_libros=None):
    """
    Convierte préstamos en matriz de interacciones usuario-libro
    SIN depender de fechas (solo frecuencia y patrones)
    
    Args:
        df_prestamos: DataFrame con columnas ['No. Cuenta', 'Usuario', 'No_adquisicion', 'Titulo', 'Clasificacion']
        df_libros: Opcional, para validar que los libros existen
    
    Returns:
        matriz_usuarios_libros: matriz sparse de interacciones
        usuario_map: diccionario {usuario_id: indice}
        libro_map: diccionario {libro_id: indice}
        metadata: información adicional para el modelo
    """
    print("📊 Construyendo matriz de préstamos mejorada...")
    
    # 1. Crear copia y normalizar identificadores
    df = df_prestamos.copy()
    
    # IMPORTANTE: Usar los nombres de columna correctos según tu CSV
    # Ajusta estos nombres si son diferentes
    df['usuario_id'] = df['No. Cuenta'].astype(str).str.strip()
    df['libro_id'] = df['No_adquisicion'].astype(str).str.strip()
    
    # 2. Validar datos
    print(f"   Usuarios únicos: {df['usuario_id'].nunique()}")
    print(f"   Libros únicos: {df['libro_id'].nunique()}")
    print(f"   Total préstamos: {len(df)}")
    
    # 3. ANÁLISIS DE PATRONES POR USUARIO
    print("\n🔍 Analizando patrones de usuarios...")
    
    # 3.1 Calcular frecuencia de préstamos por usuario
    prestamos_por_usuario = df.groupby('usuario_id').size().reset_index(name='total_prestamos')
    print(f"   Promedio préstamos/usuario: {prestamos_por_usuario['total_prestamos'].mean():.2f}")
    print(f"   Mediana préstamos/usuario: {prestamos_por_usuario['total_prestamos'].median():.0f}")
    print(f"   Máximo préstamos/usuario: {prestamos_por_usuario['total_prestamos'].max()}")
    
    # 3.2 Identificar usuarios con patrón de "explorador" vs "especialista"
    # Esto ayudará a personalizar recomendaciones
    usuarios_unicos = df.groupby('usuario_id')['libro_id'].nunique().reset_index(name='libros_distintos')
    usuarios_unicos = usuarios_unicos.merge(prestamos_por_usuario, on='usuario_id')
    usuarios_unicos['ratio_diversidad'] = usuarios_unicos['libros_distintos'] / usuarios_unicos['total_prestamos']
    
    # Clasificar usuarios por comportamiento
    usuarios_unicos['tipo_usuario'] = 'regular'
    usuarios_unicos.loc[usuarios_unicos['total_prestamos'] > usuarios_unicos['total_prestamos'].quantile(0.75), 'tipo_usuario'] = 'activo'
    usuarios_unicos.loc[usuarios_unicos['total_prestamos'] < usuarios_unicos['total_prestamos'].quantile(0.25), 'tipo_usuario'] = 'ocasional'
    usuarios_unicos.loc[usuarios_unicos['ratio_diversidad'] > 0.8, 'tipo_usuario'] = 'explorador'
    usuarios_unicos.loc[usuarios_unicos['ratio_diversidad'] < 0.3, 'tipo_usuario'] = 'especialista'
    
    print(f"\n   Tipos de usuario identificados:")
    print(f"   - Exploradores (leen temas variados): {sum(usuarios_unicos['tipo_usuario'] == 'explorador')}")
    print(f"   - Especialistas (leen mismo tema): {sum(usuarios_unicos['tipo_usuario'] == 'especialista')}")
    print(f"   - Activos (muchos préstamos): {sum(usuarios_unicos['tipo_usuario'] == 'activo')}")
    print(f"   - Ocasionales (pocos préstamos): {sum(usuarios_unicos['tipo_usuario'] == 'ocasional')}")
    
    # 4. CALCULAR PESOS DE INTERACCIÓN (basado solo en frecuencia y patrones)
    print("\n⚖️ Calculando pesos de interacción...")
    
    # 4.1 Peso base = frecuencia (más préstamos = más interés)
    frecuencia_libro_usuario = df.groupby(['usuario_id', 'libro_id']).size().reset_index(name='frecuencia')
    
    # 4.2 Aplicar pesos diferenciados por tipo de usuario
    frecuencia_libro_usuario = frecuencia_libro_usuario.merge(
        usuarios_unicos[['usuario_id', 'tipo_usuario']], 
        on='usuario_id', 
        how='left'
    )
    
    # 4.3 Calcular peso final
    def calcular_peso_interaccion(row):
        """
        Peso basado en:
        - Frecuencia base (más préstamos = más interés)
        - Factor por tipo de usuario (exploradores ponderan diferente)
        - Normalización por actividad del usuario
        """
        frecuencia = row['frecuencia']
        tipo = row['tipo_usuario']
        
        # Peso base por frecuencia (logarítmico para no sobrevalorar frecuencias altas)
        peso_base = np.log1p(frecuencia)  # log(1+frecuencia)
        
        # Factores por tipo de usuario
        factores_tipo = {
            'explorador': 1.2,    # Sus préstamos indican interés genuino en variedad
            'especialista': 1.3,   # Muy enfocado, alta probabilidad de interés real
            'activo': 1.1,          # Lectores frecuentes, peso ligeramente mayor
            'regular': 1.0,         # Comportamiento promedio
            'ocasional': 0.9        # Puede ser ruido, peso ligeramente menor
        }
        
        factor_tipo = factores_tipo.get(tipo, 1.0)
        
        return peso_base * factor_tipo
    
    frecuencia_libro_usuario['interaccion_peso'] = frecuencia_libro_usuario.apply(calcular_peso_interaccion, axis=1)
    
    # 5. CREAR MATRIZ SPARSE
    print("\n🔧 Creando matriz sparse...")
    
    # Obtener IDs únicos
    usuario_ids = frecuencia_libro_usuario['usuario_id'].unique()
    libro_ids = frecuencia_libro_usuario['libro_id'].unique()
    
    # Crear mapeos
    usuario_map = {id: i for i, id in enumerate(usuario_ids)}
    libro_map = {id: i for i, id in enumerate(libro_ids)}
    
    # Preparar datos para matriz sparse
    rows = [usuario_map[uid] for uid in frecuencia_libro_usuario['usuario_id']]
    cols = [libro_map[lid] for lid in frecuencia_libro_usuario['libro_id']]
    data = frecuencia_libro_usuario['interaccion_peso'].values
    
    # Crear matriz (forma eficiente)
    matriz_usuarios_libros = csr_matrix(
        (data, (rows, cols)), 
        shape=(len(usuario_ids), len(libro_ids))
    )
    
    print(f"   Matriz creada: {matriz_usuarios_libros.shape[0]} usuarios × {matriz_usuarios_libros.shape[1]} libros")
    print(f"   Densidad: {matriz_usuarios_libros.nnz / (matriz_usuarios_libros.shape[0] * matriz_usuarios_libros.shape[1]):.4%}")
    
    # 6. METADATA ÚTIL PARA EL MODELO
    metadata = {
        'usuario_tipos': usuarios_unicos.set_index('usuario_id')['tipo_usuario'].to_dict(),
        'frecuencia_por_usuario': prestamos_por_usuario.set_index('usuario_id')['total_prestamos'].to_dict(),
        'libros_mas_prestados': df['libro_id'].value_counts().head(20).to_dict(),
        'estadisticas': {
            'total_usuarios': len(usuario_ids),
            'total_libros': len(libro_ids),
            'total_interacciones': len(df),
            'promedio_prestamos_por_usuario': prestamos_por_usuario['total_prestamos'].mean(),
            'mediana_prestamos_por_usuario': prestamos_por_usuario['total_prestamos'].median()
        }
    }
    
    print("\n✅ Matriz construida exitosamente!")
    
    return matriz_usuarios_libros, usuario_map, libro_map, metadata


def construir_matriz_binaria_alternativa(df_prestamos):
    """
    Versión alternativa: matriz binaria simple (1 si prestó, 0 si no)
    Útil para comparar rendimiento
    """
    print("📊 Construyendo matriz binaria (alternativa)...")
    
    df = df_prestamos.copy()
    df['usuario_id'] = df['No. Cuenta'].astype(str)
    df['libro_id'] = df['No_adquisicion'].astype(str)
    
    # Eliminar duplicados (un usuario puede haber prestado el mismo libro varias veces)
    df_unico = df.drop_duplicates(subset=['usuario_id', 'libro_id'])
    
    usuario_ids = df_unico['usuario_id'].unique()
    libro_ids = df_unico['libro_id'].unique()
    
    usuario_map = {id: i for i, id in enumerate(usuario_ids)}
    libro_map = {id: i for i, id in enumerate(libro_ids)}
    
    rows = [usuario_map[uid] for uid in df_unico['usuario_id']]
    cols = [libro_map[lid] for lid in df_unico['libro_id']]
    data = [1] * len(df_unico)  # Todos con peso 1
    
    matriz_binaria = csr_matrix((data, (rows, cols)), shape=(len(usuario_ids), len(libro_ids)))
    
    print(f"   Matriz binaria: {matriz_binaria.shape}")
    
    return matriz_binaria, usuario_map, libro_map


def analizar_calidad_datos(df_prestamos, df_libros=None):
    """
    Análisis exploratorio para entender la calidad de los datos
    """
    print("=" * 60)
    print("📈 ANÁLISIS EXPLORATORIO DE DATOS DE PRÉSTAMOS")
    print("=" * 60)
    
    df = df_prestamos.copy()
    
    # 1. Estadísticas básicas
    print(f"\n📊 Estadísticas generales:")
    print(f"   Total registros: {len(df)}")
    print(f"   Usuarios únicos: {df['No. Cuenta'].nunique()}")
    print(f"   Libros únicos: {df['No_adquisicion'].nunique()}")
    
    # 2. Distribución de préstamos por usuario
    prestamos_x_usuario = df.groupby('No. Cuenta').size()
    print(f"\n👥 Distribución por usuario:")
    print(f"   Mínimo: {prestamos_x_usuario.min()}")
    print(f"   Máximo: {prestamos_x_usuario.max()}")
    print(f"   Media: {prestamos_x_usuario.mean():.2f}")
    print(f"   Mediana: {prestamos_x_usuario.median():.0f}")
    print(f"   Usuarios con 1 préstamo: {(prestamos_x_usuario == 1).sum()}")
    
    # 3. Distribución de préstamos por libro
    prestamos_x_libro = df.groupby('No_adquisicion').size()
    print(f"\n📚 Distribución por libro:")
    print(f"   Mínimo: {prestamos_x_libro.min()}")
    print(f"   Máximo: {prestamos_x_libro.max()}")
    print(f"   Media: {prestamos_x_libro.mean():.2f}")
    print(f"   Libros con 1 préstamo: {(prestamos_x_libro == 1).sum()}")
    
    # 4. Usuarios más activos
    print(f"\n⭐ Top 5 usuarios más activos:")
    top_usuarios = prestamos_x_usuario.sort_values(ascending=False).head(5)
    for usuario, count in top_usuarios.items():
        nombre = df[df['No. Cuenta'] == usuario]['Usuario'].iloc[0] if 'Usuario' in df.columns else "N/A"
        print(f"   {usuario} - {nombre}: {count} préstamos")
    
    # 5. Libros más prestados
    print(f"\n🔥 Top 5 libros más prestados:")
    top_libros = prestamos_x_libro.sort_values(ascending=False).head(5)
    for libro, count in top_libros.items():
        titulo = df[df['No_adquisicion'] == libro]['Titulo'].iloc[0] if 'Titulo' in df.columns else "N/A"
        # Truncar título si es muy largo
        if len(titulo) > 50:
            titulo = titulo[:50] + "..."
        print(f"   {libro} - {titulo}: {count} préstamos")
    
    # 6. Si hay clasificaciones, analizar categorías principales
    if 'Clasificacion' in df.columns and df['Clasificacion'].notna().any():
        print(f"\n🏷️ Análisis de clasificaciones:")
        # Extraer código Dewey (primeros 3 dígitos)
        df['dewey'] = df['Clasificacion'].str.extract(r'(\d{3})')
        top_dewey = df['dewey'].value_counts().head(5)
        print(f"   Top 5 categorías Dewey:")
        for dewey, count in top_dewey.items():
            print(f"   {dewey}: {count} préstamos")
    
    print("\n" + "=" * 60)
    
    return {
        'total_usuarios': df['No. Cuenta'].nunique(),
        'total_libros': df['No_adquisicion'].nunique(),
        'total_prestamos': len(df),
        'sparsity': 1 - (len(df) / (df['No. Cuenta'].nunique() * df['No_adquisicion'].nunique())),
        'usuarios_1_prestamo': (prestamos_x_usuario == 1).sum(),
        'libros_1_prestamo': (prestamos_x_libro == 1).sum()
    }


# EJEMPLO DE USO
if __name__ == "__main__":
    # Cargar datos
    print("Cargando datos de préstamos...")
    df_prestamos = pd.read_csv('datos_historicos.csv')
    
    # Opcional: cargar datos de libros si existen
    try:
        df_libros = pd.read_csv('libros.csv')
        print("✅ Datos de libros cargados")
    except:
        df_libros = None
        print("⚠️ No se encontró archivo de libros")
    
    # 1. Analizar calidad de datos
    metricas = analizar_calidad_datos(df_prestamos, df_libros)
    
    # 2. Construir matriz mejorada
    matriz, usuario_map, libro_map, metadata = construir_matriz_prestamos_mejorada(
        df_prestamos, 
        df_libros
    )
    
    # 3. Guardar para uso posterior
    import joblib
    joblib.dump({
        'matriz': matriz,
        'usuario_map': usuario_map,
        'libro_map': libro_map,
        'metadata': metadata
    }, 'matriz_prestamos.pkl')
    
    print("\n💾 Matriz guardada en 'matriz_prestamos.pkl'")
    
    # 4. Ejemplo de cómo acceder a los datos
    print("\n🔍 Ejemplo de acceso:")
    # Obtener índice de un usuario específico
    usuario_ejemplo = list(usuario_map.keys())[0]
    idx_usuario = usuario_map[usuario_ejemplo]
    
    # Obtener libros que prestó ese usuario
    fila_usuario = matriz[idx_usuario].toarray().flatten()
    libros_usuario = [lid for lid, idx in libro_map.items() 
                     if fila_usuario[libro_map[lid]] > 0]
    
    print(f"   Usuario: {usuario_ejemplo}")
    print(f"   Tipo: {metadata['usuario_tipos'].get(usuario_ejemplo, 'desconocido')}")
    print(f"   Libros prestados: {len(libros_usuario)}")