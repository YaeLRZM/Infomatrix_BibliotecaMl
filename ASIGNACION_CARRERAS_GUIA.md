# Asignación de Carreras Aleatorias a Alumnos - Guía Completa

## Resumen Ejecutivo

Se crearon **2 scripts Python** para asignar carreras a todos los alumnos de forma aleatoria y distribuida:

1. **`assign_random_careers.py`** - Asigna carreras aleatorias a todos los alumnos
2. **`test_careers_assignment.py`** - Valida que todas las relaciones sean correctas

## ✅ Resultado Final

```
✓ Total alumnos: 1,455
✓ Total carreras disponibles: 9
✓ Alumnos SIN carrera: 0
✓ Alumnos CON carrera válida: 1,455 (100%)
✓ Todas las tests pasaron: 8/8 ✓
```

### Distribución de Alumnos por Carrera

| Carrera | Cantidad | Porcentaje |
|---------|----------|-----------|
| Licenciatura en Administración | 191 | 13.1% |
| Ingeniería Electrónica | 173 | 11.9% |
| Ingeniería en Gestión Empresarial | 169 | 11.6% |
| Ingeniería Eléctrica | 168 | 11.5% |
| Ingeniería Química | 155 | 10.7% |
| Ingeniería Industrial | 153 | 10.5% |
| Ingeniería Mecánica | 149 | 10.2% |
| Ingeniería Civil | 149 | 10.2% |
| Ingeniería en Sistemas Computacionales | 148 | 10.2% |
| **TOTAL** | **1,455** | **100%** |

---

## 📋 Script 1: Asignar Carreras Aleatorias

### Uso

```bash
PYTHONPATH=/home/mcquen/Documentos/Infomatrix_BibliotecaMl \
  .venv/bin/python app/services/assign_random_careers.py
```

### Qué Hace

1. **Obtiene todas las carreras disponibles** (9 carreras en total)
2. **Busca alumnos sin carrera asignada** (1,455 en este caso)
3. **Asigna aleatoriamente una carrera válida** a cada alumno
4. **Valida integridad** antes de guardar
5. **Muestra estadísticas finales** con distribución por carrera

### Ejecución Exitosa

```
======================================================================
ASIGNAR CARRERAS ALEATORIAS A ALUMNOS
======================================================================

[1/4] Obteniendo carreras disponibles...
✓ Se encontraron 9 carreras:
  - Ingeniería Civil (ID: 1)
  - Ingeniería Eléctrica (ID: 2)
  - Ingeniería Electrónica (ID: 3)
  - ... (6 más)

[2/4] Buscando alumnos sin carrera...
✓ Se encontraron 1455 alumnos sin carrera

[3/4] Verificando integridad de datos...
  Total alumnos: 1455
  Con carrera: 0
  Sin carrera: 1455

[4/4] Asignando carreras aleatorias...
  Procesados: 50/1455
  Procesados: 100/1455
  ... (hasta 1450/1455)

✓ COMPLETADO EXITOSAMENTE
  Total carreras asignadas: 1455
  Alumnos sin carrera (ahora): 0

======================================================================
RESUMEN FINAL
======================================================================

Alumnos por carrera:
  Licenciatura en Administración: 191 alumnos (13.1%)
  Ingeniería Electrónica: 173 alumnos (11.9%)
  ... (distribución uniforme entre todas las carreras)

✓ Todos los 1455 alumnos tienen carrera asignada
```

### Parámetros

El script **NO requiere parámetros**. Usa automáticamente:
- Todas las carreras disponibles en la BD
- Todos los alumnos que no tienen carrera
- Asignación completamente aleatoria

---

## 🧪 Script 2: Test de Carreras Asignadas

### Uso

```bash
PYTHONPATH=/home/mcquen/Documentos/Infomatrix_BibliotecaMl \
  .venv/bin/python app/services/test_careers_assignment.py
```

### Tests Incluidos (8 Tests Total)

#### ✓ TEST 1: Verificar que NO hay alumnos sin carrera
```python
SELECT COUNT(*) FROM alumnos WHERE id_carrera IS NULL
# Resultado: 0 ✓
```

#### ✓ TEST 2: Contar total de alumnos
```
Total alumnos: 1455 ✓
```

#### ✓ TEST 3: Verificar que todas las carreras tienen alumnos
```
Todas las 9 carreras tienen al menos 1 alumno ✓
```

#### ✓ TEST 4: Verificar integridad de relaciones (JOIN)
```python
SELECT COUNT(*) FROM alumnos 
JOIN carreras ON alumnos.id_carrera = carreras.id_carrera
# Resultado: 1455 (coincide con total alumnos) ✓
```

#### ✓ TEST 5: Verificar acceso a carrera desde alumno
```python
alumno = session.query(Alumno).first()
carrera = alumno.carrera.nombre  # Relación funciona ✓
# Alumno ID 1 -> Carrera: Ingeniería Industrial
```

#### ✓ TEST 6: Consulta triple (Alumno + Persona + Carrera)
```python
SELECT alumno.id, persona.nombre, carrera.nombre
FROM alumnos
JOIN personas ON alumnos.id_persona = personas.id_persona
JOIN carreras ON alumnos.id_carrera = carreras.id_carrera

# Resultados:
# - ID 1: LOPEZ VILLANUEVA DENISSE → Ingeniería Industrial
# - ID 2: VASQUEZ SOTO CARLOS → Ingeniería Electrónica
# - ID 3: MARTINEZ HERNANDEZ ALAN ABISAI → Ingeniería Mecánica
# ... ✓
```

#### ✓ TEST 7: Estadísticas de distribución
```
Licenciatura en Administración: 191 alumnos (13.1%)
Ingeniería Electrónica: 173 alumnos (11.9%)
... (distribución uniforme) ✓
```

#### ✓ TEST 8: Validar integridad de IDs foráneos
```python
# Verifica que todos los id_carrera en alumnos
# existan en la tabla carreras
# Resultado: Todos válidos ✓
```

### Salida Exitosa

```
======================================================================
TEST: VERIFICACIÓN DE CARRERAS ASIGNADAS
======================================================================

[TEST 1] ✓ PASS - Todos los alumnos tienen carrera asignada
[TEST 2] ✓ PASS - Total alumnos: 1455
[TEST 3] ✓ PASS - Todas las 9 carreras tienen alumnos
[TEST 4] ✓ PASS - 1455 alumnos con carrera relacionada
[TEST 5] ✓ PASS - Alumno ID 1 -> Carrera: Ingeniería Industrial
[TEST 6] ✓ PASS - Consulta triple funciona correctamente
[TEST 7] ✓ PASS - Distribución de alumnos por carrera
[TEST 8] ✓ PASS - Todos los ID de carrera en alumnos son válidos

======================================================================
RESUMEN DE TESTS
======================================================================

✓ TODOS LOS TESTS PASARON (8/8)

Estadísticas Finales:
  Total alumnos: 1455
  Total carreras disponibles: 9
  Alumnos sin carrera: 0
  Alumnos con carrera válida: 1455

✓ Las relaciones Alumno-Carrera están correctamente asignadas
```

---

## 🔍 Verificación Manual (SQL)

### Verificar que todos los alumnos tienen carrera

```sql
-- Alumnos sin carrera (debe retornar 0)
SELECT COUNT(*) FROM alumnos WHERE id_carrera IS NULL;
-- Resultado: 0 ✓

-- Total alumnos con carrera
SELECT COUNT(*) FROM alumnos WHERE id_carrera IS NOT NULL;
-- Resultado: 1455 ✓
```

### Ver distribución por carrera

```sql
SELECT 
    c.nombre,
    COUNT(a.id_alumno) as cantidad,
    ROUND(COUNT(a.id_alumno) * 100.0 / 1455, 1) as porcentaje
FROM alumnos a
JOIN carreras c ON a.id_carrera = c.id_carrera
GROUP BY c.id_carrera, c.nombre
ORDER BY cantidad DESC;

-- Resultado:
-- Licenciatura en Administración    | 191 | 13.1%
-- Ingeniería Electrónica            | 173 | 11.9%
-- ... (resto de carreras)
```

### Ver ejemplos específicos

```sql
SELECT 
    a.id_alumno,
    p.nombre,
    c.nombre as carrera,
    a.semestre
FROM alumnos a
JOIN personas p ON a.id_persona = p.id_persona
JOIN carreras c ON a.id_carrera = c.id_carrera
LIMIT 10;

-- Resultado:
-- 1 | LOPEZ VILLANUEVA DENISSE    | Ingeniería Industrial | NULL
-- 2 | VASQUEZ SOTO CARLOS         | Ingeniería Electrónica | NULL
-- 3 | MARTINEZ HERNANDEZ ALAN ... | Ingeniería Mecánica | NULL
-- ... (8 registros más)
```

---

## 📊 Estructura de Datos

### Tabla: alumnos

```sql
CREATE TABLE alumnos (
    id_alumno INTEGER PRIMARY KEY,
    id_persona INTEGER FOREIGN KEY REFERENCES personas(id_persona),
    id_carrera INTEGER FOREIGN KEY REFERENCES carreras(id_carrera),  ← ACTUALIZADO
    num_control VARCHAR UNIQUE,
    semestre VARCHAR
)
```

### Tabla: carreras

```sql
CREATE TABLE carreras (
    id_carrera INTEGER PRIMARY KEY,
    nombre VARCHAR UNIQUE,
    codigo VARCHAR UNIQUE
)
```

### Relación

```
Alumno (1) ──→ (N) Carrera
  - Cada alumno tiene exactamente 1 carrera
  - Cada carrera puede tener muchos alumnos
```

---

## 🔄 Si Necesitas Ejecutar de Nuevo

### Opción 1: Actualizar alumnos existentes (sin crear duplicados)

El script `assign_random_careers.py` solo asigna carreras a alumnos que **NO** tienen carrera asignada. Si ejecutas nuevamente:

```bash
PYTHONPATH=. python app/services/assign_random_careers.py
```

Resultado:
```
✓ No hay alumnos sin carrera asignada.
No se hace nada - ya están todos asignados.
```

### Opción 2: Cambiar todas las carreras (forzar reasignación)

Si necesitas reasignar carreras completamente, ejecuta esta consulta SQL primero:

```sql
UPDATE alumnos SET id_carrera = NULL;
```

Luego ejecuta el script nuevamente.

### Opción 3: Asignar carrera específica a alumno individual

```sql
UPDATE alumnos SET id_carrera = 5 WHERE id_alumno = 123;
-- Asigna la carrera 5 (Ingeniería Industrial) al alumno 123
```

---

## 📁 Archivos Relacionados

```
app/
├── services/
│   ├── assign_random_careers.py        (Script de asignación)
│   └── test_careers_assignment.py      (Script de validación)
├── models/
│   ├── alumno.py                       (Modelo Alumno)
│   ├── carrera.py                      (Modelo Carrera)
│   └── persona.py                      (Modelo Persona)
└── database/
    └── database.py                     (Conexión)
```

---

## ✅ Checklist

- [x] Crear script para asignar carreras aleatorias
- [x] Validar que se respeten las carreras existentes
- [x] Asignar a todos los 1,455 alumnos
- [x] Mostrar progreso durante ejecución
- [x] Crear script de validación (8 tests)
- [x] Todos los tests pasan (8/8) ✓
- [x] Documentar cómo funciona
- [x] Proporcionar ejemplos SQL

---

## 🎯 Próximos Pasos Sugeridos

1. **Implementar cambio de carrera** - Endpoint para que alumno solicite cambio
2. **Auditoría** - Log de cambios de carrera con timestamps
3. **Validaciones** - Limitar cambios a ciertos períodos (ej: inicio del semestre)
4. **Reportes** - Dashboard con distribución de alumnos por carrera
5. **Notificaciones** - Enviar correo a alumnos con su carrera asignada

---

## 📞 Soporte

Si hay problemas al ejecutar los scripts:

1. **Error de módulos**: Asegúrate que PYTHONPATH esté configurado correctamente
2. **Error de conexión BD**: Verifica que PostgreSQL esté corriendo
3. **Error de permisos**: Los alumnos deben tener `id_carrera` NULL antes de asignar

**¡Problema resuelto! Todos los alumnos tienen carreras asignadas correctamente.** ✅
