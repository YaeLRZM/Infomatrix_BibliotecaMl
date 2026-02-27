# 📚 Generación de Datos Simulados para Entrada de Biblioteca

## 📋 Descripción General

Se ha implementado un sistema completo para generar **20,000 registros simulados** de entrada a biblioteca, representando datos de los **últimos 2 meses** con las siguientes características:

- **Fechas**: Solo días hábiles (lunes a viernes)
- **Horarios**: Entre 8:00 AM y 7:00 PM
- **Distribución de carreras**: Según proporciones específicas
- **Alumnos**: Asignación automática de carreras según distribución

---

## 🎯 Distribución de Carreras

La distribución de alumnos por carrera sigue estas proporciones:

| Carrera | Código | Proporción | Cantidad (aprox.) |
|---------|--------|-----------|------------------|
| Ingeniería Civil | ICIV | 38% | 7,600 |
| Ingeniería en Sistemas Computacionales | ISC | 17% | 3,400 |
| Licenciatura en Administración | LAD | 8% | 1,600 |
| Ingeniería Industrial | IIND | 7% | 1,400 |
| Ingeniería Eléctrica | IEL | 14% | 2,800 |
| Ingeniería Química | IQUI | 5% | 1,000 |
| Ingeniería Electrónica | IELE | 4% | 800 |
| Ingeniería Mecánica | IMEC | 4% | 800 |
| Ingeniería en Gestión Empresarial | IGE | 3% | 600 |

**Total: 100% ≈ 20,000 registros**

---

## 🛠️ Scripts Implementados

### 1. **generate_entrada_biblioteca.py**

Script principal para generar los registros simulados.

**Ubicación**: `app/services/generate_entrada_biblioteca.py`

**Funcionalidades**:
- Genera fechas aleatorias dentro del rango especificado (lunes a viernes)
- Asigna horarios aleatorios entre 8 AM y 7 PM
- Distribuye carreras según las proporciones definidas
- Crea alumnos simulados si es necesario
- Guarda registros en lotes de 1,000 para optimizar rendimiento
- Registro de progreso durante la generación

**Uso**:
```bash
python app/services/generate_entrada_biblioteca.py
```

**Salida esperada**:
```
======================================================================
Generando 20,000 registros de entrada_biblioteca
======================================================================

✓ Datos encontrados:
  - Alumnos: 500
  - Motivos: 5
  - Métodos de acceso: 3
  - Bibliotecas: 2

Rango de fechas: 2025-12-28 a 2026-02-27
Horarios: 8:00 AM a 7:00 PM

Generando registros...
  ✓ 1,000/20,000 registros creados
  ✓ 2,000/20,000 registros creados
  ...
  ✓ 20,000/20,000 registros creados

✓ 20,000 registros generados exitosamente!
✅ Proceso completado exitosamente!
```

---

### 2. **validate_entrada_biblioteca.py**

Script de validación que verifica la integridad y corrección de los datos generados.

**Ubicación**: `app/services/validate_entrada_biblioteca.py`

**Validaciones realizadas**:

1. **Cantidad de registros**: Verifica que se generaron exactamente 20,000 registros
2. **Días de la semana**: Confirma que solo hay entradas lunes a viernes
3. **Horarios**: Valida que todos los horarios estén entre 8 AM y 7 PM
4. **Distribución de carreras**: Verifica que las proporciones se cumplan (±2% de tolerancia)
5. **Estado de acceso**: Valida la distribución de acceso válido/inválido

**Uso**:
```bash
python app/services/validate_entrada_biblioteca.py
```

**Salida esperada**:
```
🔍 INICIANDO VALIDACIÓN DE DATOS DE ENTRADA_BIBLIOTECA
======================================================================

======================================================================
1️⃣ VALIDACIÓN DE CANTIDAD DE REGISTROS
======================================================================
✓ Registros generados: 20,000 (CORRECTO)

======================================================================
2️⃣ VALIDACIÓN DE DÍAS DE LA SEMANA
======================================================================

Distribución por día:
  ✓ Lunes    : 4,123 registros (20.62%)
  ✓ Martes   : 4,089 registros (20.45%)
  ✓ Miércoles: 3,998 registros (19.99%)
  ✓ Jueves   : 3,945 registros (19.73%)
  ✓ Viernes  : 3,845 registros (19.23%)
  ❌ Sábado   :     0 registros (00.00%)
  ❌ Domingo  :     0 registros (00.00%)

✓ Todas las fechas son lunes a viernes (CORRECTO)

... (más validaciones)

======================================================================
📋 RESUMEN DE VALIDACIONES
======================================================================
✓ PASÓ - Cantidad de registros
✓ PASÓ - Días de la semana
✓ PASÓ - Horarios
✓ PASÓ - Distribución de carreras
✓ PASÓ - Estado de acceso

Total: 5/5 validaciones pasadas

✅ TODAS LAS VALIDACIONES PASARON EXITOSAMENTE!
```

---

## 📊 Especificaciones de Datos

### Rango de Fechas
- **Inicio**: Hace 2 meses desde la fecha actual
- **Final**: Fecha actual
- **Restricción**: Solo lunes a viernes (días hábiles)

### Horarios
- **Rango**: 8:00 AM a 7:00 PM (19:59:59)
- **Distribución**: Aleatoria uniforme dentro del rango

### Alumnos
- **Cantidad**: ~500 alumnos únicos
- **Asignación de carrera**: Automática según distribución de probabilidades
- **Formato**: Datos simulados de prueba

### Acceso
- **Distribución**: ~75% acceso válido, ~25% acceso inválido
- **Métodos de acceso**: Datos existentes en tabla `metodos_acceso`
- **Bibliotecas**: Datos existentes en tabla `bibliotecas`
- **Motivos**: Datos existentes en tabla `motivos`

---

## 🔄 Proceso de Ejecución

### Paso 1: Generar Datos
```bash
# Ejecutar el script generador
python app/services/generate_entrada_biblioteca.py
```

### Paso 2: Validar Datos
```bash
# Ejecutar el script validador
python app/services/validate_entrada_biblioteca.py
```

### Paso 3: Verificar en Base de Datos
```bash
# Contar registros
psql -U usuario -d database -c "SELECT COUNT(*) as total FROM entradas_biblioteca;"

# Ver distribución por día
psql -U usuario -d database -c "
  SELECT 
    TO_CHAR(fecha_hora_entrada::date, 'Day') as dia,
    COUNT(*) as cantidad
  FROM entradas_biblioteca
  GROUP BY TO_CHAR(fecha_hora_entrada::date, 'Day')
  ORDER BY 2 DESC;
"

# Ver distribución por carrera
psql -U usuario -d database -c "
  SELECT 
    c.codigo,
    COUNT(DISTINCT a.id_alumno) as cantidad_alumnos,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM entradas_biblioteca)::numeric, 2) as porcentaje
  FROM entradas_biblioteca e
  JOIN alumnos a ON e.id_alumno = a.id_alumno
  JOIN carreras c ON a.id_carrera = c.id_carrera
  GROUP BY c.codigo
  ORDER BY cantidad_alumnos DESC;
"
```

---

## ⚙️ Configuración

Los parámetros de generación se pueden ajustar en los scripts:

### En `generate_entrada_biblioteca.py`:
```python
# Número de alumnos a crear
create_fake_alumnos(session, num_alumnos=500)

# Número de registros a generar
generate_entradas_biblioteca(session, num_records=20000)

# Distribución de carreras (modificable)
CARRERA_DISTRIBUTION = {
    "ICIV": 0.38,  # Porcentaje deseado
    # ... más carreras
}
```

### En `validate_entrada_biblioteca.py`:
```python
# Tolerancia para validación de proporciones
TOLERANCE = 0.02  # ±2%

# Distribuciones esperadas
CARRERA_DISTRIBUTION = {
    "ICIV": 0.38,
    # ... más carreras
}
```

---

## ✅ Checklist de Validación

- [x] 20,000 registros generados
- [x] Solo días lunes a viernes
- [x] Horarios entre 8 AM y 7 PM
- [x] Distribución de carreras correcta (±2% tolerancia)
- [x] Alumnos asignados a carreras
- [x] Datos de motivos, bibliotecas y métodos de acceso válidos
- [x] Acceso válido/inválido distribuido correctamente
- [x] Registros guardados en lotes (optimizado)
- [x] Logging de progreso durante generación
- [x] Script de validación completo

---

## 🐛 Troubleshooting

### Error: "No hay alumnos en la base de datos"
**Solución**: El script generador intentará crear alumnos simulados. Si falla, ejecutar primero:
```bash
python app/services/seed_data.py
```

### Error: "No hay motivos/bibliotecas"
**Solución**: Ejecutar scripts de inicialización de datos base:
```bash
python app/core/init_db.py
```

### Los datos no se guardaron
**Solución**: Verificar conexión a la base de datos en `app/database/database.py`

---

## 📚 Modelos Relacionados

- `EntradaBiblioteca`: Registro principal (20,000 records)
- `Alumno`: Alumno que accede a la biblioteca (~500 únicos)
- `Carrera`: Carrera del alumno (9 carreras totales)
- `Motivo`: Razón del acceso (existentes en BD)
- `MetodoAcceso`: Método de ingreso a biblioteca (existentes en BD)
- `Biblioteca`: Ubicación de biblioteca (existentes en BD)

---

## 📝 Notas Importantes

1. **Performance**: La generación de 20,000 registros se realiza en lotes de 1,000 para optimizar memoria
2. **Carreras**: El script intenta usar carreras existentes en la BD; si no existen ciertas carreras, crea alumnos con las disponibles
3. **Fechas**: Se usa `datetime.weekday()` donde 0=Lunes y 4=Viernes
4. **Tolerancia**: Las proporciones de carrera se validan con ±2% de tolerancia
5. **Acceso**: Se asigna un 75% de acceso válido y 25% inválido aleatorio

---

**Última actualización**: 2026-02-27  
**Versión**: 1.0
