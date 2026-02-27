# Sistema de Recomendación ML - Implementación Completa

## 📋 Resumen de Implementación

Se ha implementado un **sistema de recomendación de libros basado en k-NN colaborativo** con filtro de contenido para la plataforma Infomatrix. El sistema utiliza técnicas de Machine Learning para personalizar referencias según preferencias y comportamiento de usuarios.

---

## 🏗️ Arquitectura del Sistema

### 1. **Modelos de Datos** ✅
Se crearon 3 nuevas tablas en PostgreSQL:

```
✓ preferencias_usuario
  - Almacena 5 keywords seleccionadas por usuario
  - Orden de preferencia (1-5)
  - Índice en usuario_id para consultas rápidas

✓ scores_libros
  - Cache de recomendaciones pre-calculadas
  - 3 scores: colaborativo, contenido, popularidad
  - Score final hibridado (60%, 30%, 10%)
  - Índices en usuario_id y score_final para performance

✓ entrenamientos_ml
  - Auditoría de cada ejecución del modelo
  - Métricas: precisión, recall, f1
  - Estado y mensajes de error
```

**Cambios a modelos existentes:**
- `Usuario`: agregadas relaciones a preferencias y scores
- `Libro`: agregados campos `frecuencia_prestamos` y `popularidad_score`

---

## 🧠 Motor de Machine Learning

### Flujo del Algoritmo k-NN Colaborativo:

```
┌─ Usuario selecciona 5 keywords ─────┐
│                                      │
└─→ PASO 1: VECTORIZACIÓN             │
    ├─ Preferencias usuario (vector)  │
    ├─ Histórico de préstamos (vector)│
    └─ Matriz usuario-keyword         │
                                      │
        ↓                              │
    PASO 2: ENCONTRAR k-VECINOS (k=5)│
    ├─ Calcular similitud coseno      │
    ├─ Distancia euclidiana           │
    └─ Top 5 usuarios similares       │
                                      │
        ↓                              │
    PASO 3: RECOPILAR LIBROS          │
    ├─ Libros de usuarios similares   │
    └─ Excluir libros ya prestados    │
                                      │
        ↓                              │
    PASO 4: CALCULAR SCORES           │
    ├─ Score Colaborativo (60%)       │
    │   └─ Promedio ponderado similitud
    ├─ Score Contenido (30%)          │
    │   └─ Matching keywords TF-IDF   
    └─ Score Popularidad (10%)        │
        └─ Frecuencia de préstamos    │
                                      │
        ↓                              │
    PASO 5: RANKING FINAL             │
    ├─ Score_final = 0.6*colab        │
    │                 + 0.3*contenido │
    │                 + 0.1*popularidad
    └─ Top 15 libros ordenados        │
                                      │
        ↓                              │
    RESULTADO: Recomendaciones con:   │
    ├─ Titulo, autor, portada (URL)   │
    ├─ Score 0-100 con desglose       │
    ├─ Razón legible                  │
    └─ Keywords que hacen match       │
```

### Módulos del Engine:

```
app/ml/
├── vectorizer.py
│   └─ VectorizerML: Convierte datos a vectores numéricos
│       ├─ vectorizar_preferencias_usuario()
│       ├─ vectorizar_prestamos_usuario()
│       ├─ vectorizar_libro()
│       ├─ matriz_usuario_keyword()
│       └─ matriz_libro_keyword()
│
├── similarity.py
│   └─ SimilarityCalculator: Métricas de similitud
│       ├─ similitud_coseno()
│       ├─ distancia_euclidiana()
│       ├─ k_vecinos() ← CORE del k-NN
│       └─ similitud_libro_usuario()
│
├── recommendation_engine.py
│   └─ RecommendationEngine: Orquestador principal
│       ├─ generar_recomendaciones() ← ENTRADA
│       ├─ guardar_recomendaciones_cache()
│       └─ obtener_recomendaciones_cache()
│
├── training.py
│   ├─ actualizar_frecuencia_prestamos()
│   ├─ calcular_popularidad_scores()
│   ├─ entrenar_modelo_completo() ← TAREA AUTOMÁTICA
│   └─ obtener_estado_entrenamiento()
│
└── __init__.py
```

---

## 🔌 Endpoints REST API

### 1. **POST** `/api/v1/usuarios/{usuario_id}/preferencias`
Guardar 5 keywords seleccionadas (ordenadas por preferencia).

**Request:**
```json
{
  "keyword_ids": [1, 5, 12, 8, 23]
}
```

**Response (201):**
```json
{
  "usuario_id": 1,
  "total_guardadas": 5,
  "keywords": [
    {"id": 1, "palabra": "Machine Learning", "orden": 1},
    {"id": 5, "palabra": "Python", "orden": 2}
  ],
  "mensaje": "Preferencias guardadas exitosamente"
}
```

---

### 2. **GET** `/api/v1/usuarios/{usuario_id}/preferencias`
Obtener preferencias actuales del usuario.

**Response (200):**
```json
{
  "usuario_id": 1,
  "tiene_preferencias": true,
  "total": 5,
  "preferencias": [...]
}
```

---

### 3. **GET** `/api/v1/recomendaciones/{usuario_id}`
Obtener top 15 libros recomendados.

**Query Parameters:**
- `recalcular=false` (opcional): fuerza recálculo en lugar de usar caché

**Response (200):**
```json
{
  "usuario_id": 1,
  "total": 15,
  "recomendaciones": [
    {
      "libro_id": 45,
      "titulo": "Machine Learning Mastery",
      "autor": "John Doe",
      "url_imagen": "https://...",
      "score_final": 92,
      "score_colaborativo": 95,
      "score_contenido": 88,
      "score_popularidad": 85,
      "razon": "Usuarios similares también leyeron este libro",
      "keywords_match": ["Machine Learning", "Python"],
      "fecha_generacion": "2026-02-27T10:30:00"
    },
    ...
  ],
  "fecha_generacion": "2026-02-27T10:30:00",
  "desde_cache": false
}
```

---

### 4. **GET** `/api/v1/keywords/disponibles`
Listar todas las keywords con frecuencia de uso.

**Response (200):**
```json
{
  "total": 150,
  "keywords": [
    {"id": 1, "palabra": "Machine Learning", "frecuencia": 234},
    {"id": 2, "palabra": "Python", "frecuencia": 567},
    ...
  ]
}
```

---

### 5. **GET** `/api/v1/ml/status`
Estado actual del modelo ML.

**Response (200):**
```json
{
  "estado": "completado",
  "fecha_inicio": "2026-02-27T00:00:00",
  "fecha_fin": "2026-02-27T00:15:30",
  "libros_procesados": 1250,
  "usuarios_procesados": 348,
  "scores_generados": 5220,
  "precision": 0.87,
  "version_algoritmo": "1.0",
  "siguiente_entrenamiento": "2026-02-28T00:00:00"
}
```

---

### 6. **POST** `/api/v1/ml/entrenar` (ADMIN ONLY)
Fuerza entrenamiento inmediato del modelo.

**Response (202 Accepted):**
```json
{
  "estado": "completado",
  "fecha_inicio": "2026-02-27T10:30:00",
  "mensaje": "Entrenamiento completado exitosamente"
}
```

---

## ⏰ Entrenamiento Automático (APScheduler)

### Configuración:
- **Frecuencia**: Cada 24 horas
- **Hora**: 00:00 (medianoche)
- **Componentes del entrenamiento**:

```
1. Actualizar frecuencia_prestamos en todos los libros
2. Recalcular popularidad_score (0-100)
3. Para cada usuario:
   - Generar recomendaciones (generar_recomendaciones)
   - Guardar en caché (scores_libros)
4. Registrar estadísticas en entrenamientos_ml
5. Log de ejecución
```

### Flujo de Inicialización:
```
uvicorn app.main:app --reload
    ↓
@app.on_event("startup")
    ├─ Base.metadata.create_all() → crear tablas
    ├─ create_db() → inicializar datos
    └─ iniciar_scheduler() → ⏰ APScheduler running
         └─ Job: "entrenar_modelo_diario" en cron (0, 0)
```

### Logging:
Todos los entrenamientos se registran en:
- Consola: `logging` nivel INFO
- Base de datos: tabla `entrenamientos_ml`

---

## 📊 Datos de Entrada/Salida

### Datos que Consume el Algoritmo:
1. **Tabla usuarios** → IDs y relaciones
2. **Tabla preferencias_usuario** → 5 keywords por usuario
3. **Tabla prestamos** → Histórico de lectura
4. **Tabla libros** → Metadata y keywords
5. **Tabla libros_keywords** → Relación muchos-a-muchos

### Datos que Produce:
1. **Tabla scores_libros** → Cache de recomendaciones
2. **Tabla entrenamientos_ml** → Auditoría y métricas
3. **Response API** → JSON con recomendaciones + scores

---

## 🚀 Commits Realizados (Rama: model_ml)

```
03dd097 - feat: Configurar entrenamiento automático - APScheduler cada 24 horas
9705f47 - feat: Crear endpoints ML - preferencias, recomendaciones, keywords, status
66c4083 - feat: Implementar motor ML - vectorizer, similarity, recommendation_engine, training
4d988e3 - feat: Crear modelos SQL para ML - PreferenciaUsuario, ScoreLibro, EntrenabilidadML
```

---

## 📁 Estructura de Carpetas

```
app/
├── ml/                              ← NUEVO: Motor ML
│   ├── __init__.py
│   ├── vectorizer.py               (Feature engineering)
│   ├── similarity.py               (Cálculos de similitud)
│   ├── recommendation_engine.py    (Orquestador principal)
│   └── training.py                 (Entrenamiento automático)
│
├── models/                         ← MODIFICADO
│   ├── usuario.py                 (+ relaciones ML)
│   ├── libro.py                   (+ frecuencia_prestamos)
│   ├── preferencia_usuario.py      (NUEVO)
│   ├── score_libro.py              (NUEVO)
│   └── entrenamiento_ml.py         (NUEVO)
│
├── schemas/                        ← NUEVO
│   ├── recomendacion_schema.py
│   └── preferencia_schema.py
│
├── routes/                         ← NUEVO
│   └── recommendations_routes.py   (5 nuevos endpoints)
│
├── services/                       ← NUEVO
│   └── recommendation_service.py   (Lógica reutilizable)
│
├── core/
│   └── scheduler.py                (NUEVO: APScheduler)
│
└── main.py                         (MODIFICADO: imports, startup/shutdown)
```

---

## 🔧 Dependencias Instaladas

```
APScheduler==3.10.4   ← Entrenamiento automático
scikit-learn==1.8.0   ← ML (ya existía)
scipy==1.17.1         ← Matrices (ya existía)
numpy==3.24.3         ← Vectores (ya existía)
pandas==3.0.1         ← Data (ya existía)
```

---

## ✅ Validaciones Implementadas

1. **Usuarios**: Verificar existencia en endpoint de preferencias
2. **Keywords**: Validar 5 IDs, sin duplicados, validar existencia
3. **Permisos**: Usuario solo puede modificar sus propias preferencias
4. **Datos incompletos**: Error si usuario sin preferencias solicita recomendaciones
5. **Integridad ML**: Verificar matrices no-vacías antes de cálculos

---

## 📈 Métricas y Monitoreo

### Tabla EntrenamillentoML rastrea:
- `libros_procesados`: Total de libros en el sistema
- `usuarios_procesados`: Usuarios con preferencias
- `scores_generados`: Recomendaciones generadas
- `precision, recall, f1_score`: Métricas de ML (para futuro)
- `estado`: completado | error | en_progreso
- `fecha_inicio/fin`: Timestamp de ejecución

### Tabla ScoreLi registra:
- `score_colaborativo`: Basado en k-NN
- `score_contenido`: Basado en keywords
- `score_popularidad`: Basado en frecuencia
- `score_final`: Combinación ponderada
- `razon_recomendacion`: Texto explicativo

---

## 🎯 Próximos Pasos (Opcionales)

1. **Mejorar Precisión**: Validación cruzada contra préstamos futuros
2. **A/B Testing**: Comparar ponderaciones (60/30/10)
3. **Hibridación Avanzada**: Incluir autores, editoriales
4. **Cold Start**: Manejo de usuarios nuevos sin histórico
5. **Diversidad**: Evitar recomendaciones repetidas
6. **Real-time**: Cache invalidation cuando hay nuevos préstamos
7. **Explicabilidad**: Graphs de similitud usuario-usuario

---

## 📝 Notas Importantes

- **Cache Strategy**: Recomendaciones se cachean en `scores_libros`. Usar `?recalcular=true` para forzar recálculo
- **Performance**: Matriz usuario-keyword es sparse. O(n*m) donde n=usuarios, m=keywords
- **Escalabilidad**: Para >10k usuarios, considerar SVD o matriz factorization
- **Entrenamiento**: 24h configurado a medianoche. Ajustar en `scheduler.py`

