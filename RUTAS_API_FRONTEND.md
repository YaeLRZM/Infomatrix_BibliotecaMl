# 🔧 RUTAS CORRECTAS - API BACKEND

## 📍 PROBLEMA ACTUAL

El frontend está intentando acceder a rutas sin prefijo:
```
❌ GET http://127.0.0.1:8000/usuarios/5/preferencias           → 404
❌ GET http://127.0.0.1:8000/keywords/disponibles              → 404
```

**Razon:** El router del backend tiene el prefijo `/api/v1`

---

## ✅ RUTAS CORRECTAS (USE ESTAS)

### 🌐 URL Base
```
http://127.0.0.1:8000/api/v1
```

### 1️⃣ Obtener Keywords Disponibles
```
GET /api/v1/keywords/disponibles

✅ CORRECTA: http://127.0.0.1:8000/api/v1/keywords/disponibles

Response:
{
  "total": 3640,
  "keywords": [
    {
      "id": 40,
      "palabra": "BUSINESS & ECONOMICS",
      "frecuencia": 161
    },
    ...
  ]
}
```

---

### 2️⃣ Obtener Preferencias del Usuario
```
GET /api/v1/usuarios/{usuario_id}/preferencias

✅ CORRECTA: http://127.0.0.1:8000/api/v1/usuarios/5/preferencias

Response (200):
{
  "usuario_id": 5,
  "preferencias": [
    {
      "posicion": 1,
      "palabra": "EDUCATION"
    },
    {
      "posicion": 2,
      "palabra": "BUSINESS"
    },
    ...
  ]
}

Response (404):
"Usuario no encontrado o sin preferencias"
```

---

### 3️⃣ Guardar Preferencias del Usuario
```
POST /api/v1/usuarios/{usuario_id}/preferencias

✅ CORRECTA: http://127.0.0.1:8000/api/v1/usuarios/5/preferencias

Body (JSON):
{
  "keywords": [40, 55, 66, 63, 119]  // Array de 5 keyword IDs
}

Response (200):
{
  "mensaje": "Preferencias guardadas correctamente",
  "keywords": [
    {"posicion": 1, "palabra": "BUSINESS & ECONOMICS"},
    ...
  ]
}

Response (400):
"Se deben enviar exactamente 5 keywords"
"Hay keywords duplicadas"
"Algunos keywords no existen"
```

---

### 4️⃣ Obtener Recomendaciones (PRINCIPAL)
```
GET /api/v1/recomendaciones/{usuario_id}

✅ CORRECTA: http://127.0.0.1:8000/api/v1/recomendaciones/5

Query Parameters (opcionales):
  • ?recalcular=true   → Fuerza recálculo (ignora caché)

Response (200):
{
  "usuario_id": 5,
  "total": 15,
  "recomendaciones": [
    {
      "libro_id": 11,
      "titulo": "LA COMPETITIVIDAD EN LAS PEQUEÑAS...",
      "autor": "NESTOR RAFAEL BENITIZ OROZCO",
      "url_imagen": "https://covers.openlibrary.org/b/id/...",
      "score_final": 46.25,
      "score_colaborativo": 76.67,
      "score_contenido": 0.0,
      "score_popularidad": 2.49,
      "razon": "Recomendado basado en tu perfil",
      "keywords_match": ["EDUCATION"],
      "fecha_generacion": "2026-02-27T02:40:40.223590"
    },
    ... (14 más)
  ]
}

Response (404):
"Usuario no encontrado"
```

---

### 5️⃣ Ver Estado del Modelo ML
```
GET /api/v1/ml/status

✅ CORRECTA: http://127.0.0.1:8000/api/v1/ml/status

Response (200):
{
  "estado": "nunca_entrenado",
  "fecha_inicio": null,
  "fecha_fin": null,
  "libros_procesados": 0,
  "usuarios_procesados": 0,
  "scores_generados": 0,
  "precision": null,
  "version_algoritmo": "1.0",
  "siguiente_entrenamiento": null
}

Estados posibles:
  "nunca_entrenado" - Aún no se ha entrenado
  "entrenando" - Proceso en marcha
  "entrenado" - Listo para usar
  "error" - Error en último intento
```

---

### 6️⃣ Forzar Entrenamiento (ADMIN ONLY)
```
POST /api/v1/ml/entrenar

✅ CORRECTA: http://127.0.0.1:8000/api/v1/ml/entrenar

Response (202):
{
  "mensaje": "Entrenamiento iniciado",
  "estado": "entrenando",
  "fecha_inicio": "2026-02-27T03:00:00"
}
```

---

## 📋 TABLA RESUMEN - MAPEO DE RUTAS

| Función | Método | URL Actual ❌ | URL Correcta ✅ | Status |
|---------|--------|--------------|----------------|--------|
| Listar Keywords | GET | `/keywords/disponibles` | `/api/v1/keywords/disponibles` | 404 |
| Obtener Prefs | GET | `/usuarios/{id}/preferencias` | `/api/v1/usuarios/{id}/preferencias` | 404 |
| Guardar Prefs | POST | `/usuarios/{id}/preferencias` | `/api/v1/usuarios/{id}/preferencias` | 404 |
| Recomendaciones | GET | `/recomendaciones/{id}` | `/api/v1/recomendaciones/{id}` | 404 |
| Estado ML | GET | `/ml/status` | `/api/v1/ml/status` | 404 |
| Entrenar ML | POST | `/ml/entrenar` | `/api/v1/ml/entrenar` | 404 |

---

## 🔧 CÓMO CORREGIR EN EL FRONTEND

### Opción 1: Actualizar la Base URL (RECOMENDADO)

En `bibliotecaService.ts`, cambiar:
```typescript
// ❌ ANTES:
const API_BASE = 'http://127.0.0.1:8000';

// ✅ DESPUÉS:
const API_BASE = 'http://127.0.0.1:8000/api/v1';
```

Entonces las rutas quedarían:
```typescript
// ✅ AHORA FUNCIONA:
getKeywords: async () => {
    const response = await axios.get(`${API_BASE}/keywords/disponibles`);
    return response.data;
}

obtenerPreferencias: async (usuarioId: number) => {
    const response = await axios.get(`${API_BASE}/usuarios/${usuarioId}/preferencias`);
    return response.data;
}

getRecommendations: async (usuarioId: number) => {
    const response = await axios.get(`${API_BASE}/recomendaciones/${usuarioId}`);
    return response.data;
}
```

### Opción 2: Actualizar cada URL individualmente

Si prefieres actualizarlas una por una:
```typescript
// ❌ ANTES
axios.get('http://127.0.0.1:8000/keywords/disponibles')

// ✅ DESPUÉS
axios.get('http://127.0.0.1:8000/api/v1/keywords/disponibles')
```

---

## 📦 ARCHIVOS A ACTUALIZAR EN EL FRONTEND

| Archivo | Cambios Requeridos |
|---------|-------------------|
| `bibliotecaService.ts` | Actualizar base URL o cada endpoint |
| `Biblioteca.tsx` | ✅ No requiere cambios (usa el service) |
| `KeywordSelector.tsx` | ✅ No requiere cambios (usa el service) |
| Otros componentes | ✅ No requieren cambios |

---

## 🚀 VERIFICAR QUE FUNCIONA

Después de actualizar, verifica en la consola del navegador:

```javascript
// En DevTools Console:
fetch('http://127.0.0.1:8000/api/v1/keywords/disponibles')
  .then(r => r.json())
  .then(d => console.log(d))

// Debe retornar: { total: 3640, keywords: [...] }
```

---

## ✅ CHECKLIST DE CORRECCIÓN

- [ ] Actualizar `API_BASE` en `bibliotecaService.ts` a `http://127.0.0.1:8000/api/v1`
- [ ] Verificar que no hay otras URLs hardcodeadas sin el prefijo
- [ ] Limpiar caché del navegador (Ctrl+Shift+Delete)
- [ ] Recargar la página (Ctrl+R)
- [ ] Ver en DevTools que las requests van a `/api/v1/...`
- [ ] Verificar que el status es 200 (no 404)

---

## 🔗 EJEMPLO COMPLETO DE CONFIGURACIÓN

**`bibliotecaService.ts`:**
```typescript
import axios from 'axios';

const API_BASE = 'http://127.0.0.1:8000/api/v1';  // ← CAMBIAR AQUÍ

export const bibliotecaService = {
  
  // GET /api/v1/keywords/disponibles
  getKeywords: async () => {
    try {
      const response = await axios.get(`${API_BASE}/keywords/disponibles`);
      return response.data;
    } catch (error) {
      console.error('Error cargando keywords:', error);
      throw error;
    }
  },

  // GET /api/v1/usuarios/{usuario_id}/preferencias
  obtenerPreferencias: async (usuarioId: number) => {
    try {
      const response = await axios.get(
        `${API_BASE}/usuarios/${usuarioId}/preferencias`
      );
      return response.data;
    } catch (error) {
      console.error('Error obteniendo preferencias:', error);
      throw error;
    }
  },

  // POST /api/v1/usuarios/{usuario_id}/preferencias
  guardarPreferencias: async (usuarioId: number, keywords: number[]) => {
    try {
      const response = await axios.post(
        `${API_BASE}/usuarios/${usuarioId}/preferencias`,
        { keywords }
      );
      return response.data;
    } catch (error) {
      console.error('Error guardando preferencias:', error);
      throw error;
    }
  },

  // GET /api/v1/recomendaciones/{usuario_id}
  getRecommendations: async (usuarioId: number, recalcular = false) => {
    try {
      const url = recalcular 
        ? `${API_BASE}/recomendaciones/${usuarioId}?recalcular=true`
        : `${API_BASE}/recomendaciones/${usuarioId}`;
      
      const response = await axios.get(url);
      return response.data;
    } catch (error) {
      console.error('Error cargando recomendaciones:', error);
      throw error;
    }
  },

  // GET /api/v1/ml/status
  getStatus: async () => {
    try {
      const response = await axios.get(`${API_BASE}/ml/status`);
      return response.data;
    } catch (error) {
      console.error('Error obteniendo status:', error);
      throw error;
    }
  }
};
```

---

## 📌 RESUMEN

**El problema es simple:**
- El backend tiene todas las rutas bajo `/api/v1`
- El frontend las está buscando sin ese prefijo
- **Solución:** Agregar `/api/v1` a la URL base

**Cambio Mínimo Requerido:**
```
API_BASE = 'http://127.0.0.1:8000/api/v1'
```

Eso es todo. Con este cambio, todas las rutas funcionarán correctamente. ✅
