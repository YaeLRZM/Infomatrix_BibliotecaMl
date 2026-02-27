# Documentación: Consumo de API Recomendaciones desde React

> Guía completa para integrar el sistema de recomendaciones de Machine Learning en tu aplicación React

---

## 📋 Índice

1. [Configuración Inicial](#configuración-inicial)
2. [Endpoints Disponibles](#endpoints-disponibles)
3. [Ejemplos de Código React](#ejemplos-de-código-react)
4. [Flujo Típico de Usuario](#flujo-típico-de-usuario)
5. [Manejo de Errores](#manejo-de-errores)
6. [Testing](#testing)

---

## Configuración Inicial

### 1. Crear cliente API

**`services/api.js`** o **`utils/apiClient.ts`**

```javascript
// React con fetch
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

class RecommendationAPI {
  constructor(token = null) {
    this.token = token;
    this.headers = {
      'Content-Type': 'application/json',
      ...(token && { 'Authorization': `Bearer ${token}` })
    };
  }

  async request(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;
    
    try {
      const response = await fetch(url, {
        ...options,
        headers: this.headers
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || `HTTP ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error(`API Error [${endpoint}]:`, error);
      throw error;
    }
  }

  // Métodos
  obtenerKeywords() {
    return this.request('/keywords/disponibles');
  }

  guardarPreferencias(usuarioId, keywordIds) {
    return this.request(`/usuarios/${usuarioId}/preferencias`, {
      method: 'POST',
      body: JSON.stringify({ keyword_ids: keywordIds })
    });
  }

  obtenerPreferencias(usuarioId) {
    return this.request(`/usuarios/${usuarioId}/preferencias`);
  }

  obtenerRecomendaciones(usuarioId, recalcular = false) {
    const url = `/recomendaciones/${usuarioId}?recalcular=${recalcular}`;
    return this.request(url);
  }

  obtenerStatusML() {
    return this.request('/ml/status');
  }

  forzarEntrenamiento() {
    return this.request('/ml/entrenar', { method: 'POST' });
  }
}

export default RecommendationAPI;
```

### 2. Usar con Axios (alternativa)

```javascript
import axios from 'axios';

const apiClient = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  headers: {
    'Content-Type': 'application/json'
  }
});

// Interceptor para token
apiClient.interceptors.request.use(config => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default apiClient;
```

---

## Endpoints Disponibles

### 1. Obtener Keywords

```
GET /keywords/disponibles
```

**Response:**
```json
{
  "total": 150,
  "keywords": [
    {
      "id": 1,
      "palabra": "Machine Learning",
      "frecuencia": 234
    },
    {
      "id": 2,
      "palabra": "Python",
      "frecuencia": 567
    }
  ]
}
```

---

### 2. Guardar Preferencias (5 keywords)

```
POST /usuarios/{usuario_id}/preferencias
```

**Request Body:**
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
    {
      "id": 1,
      "palabra": "Machine Learning",
      "orden": 1
    }
  ],
  "mensaje": "Preferencias guardadas exitosamente"
}
```

---

### 3. Obtener Preferencias Guardadas

```
GET /usuarios/{usuario_id}/preferencias
```

**Response:**
```json
{
  "usuario_id": 1,
  "tiene_preferencias": true,
  "total": 5,
  "preferencias": [
    {
      "id": 1,
      "palabra": "Machine Learning",
      "orden": 1
    }
  ]
}
```

---

### 4. Obtener Recomendaciones (PRINCIPAL)

```
GET /recomendaciones/{usuario_id}?recalcular=false
```

**Query Parameters:**
- `recalcular` (opcional, default=false): Si es `true`, recalcula en lugar de usar caché

**Response:**
```json
{
  "usuario_id": 1,
  "total": 15,
  "recomendaciones": [
    {
      "libro_id": 45,
      "titulo": "Machine Learning Mastery",
      "autor": "John Doe, Jane Smith",
      "url_imagen": "https://storage.example.com/covers/ml-mastery.jpg",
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

### 5. Status del Modelo ML

```
GET /ml/status
```

**Response:**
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

## Ejemplos de Código React

### 1. Hook Custom para Seleccionar Preferencias

```javascript
// hooks/usePreferencias.js

import { useState, useEffect } from 'react';
import RecommendationAPI from '../services/api';

export function usePreferencias(usuarioId) {
  const [keywords, setKeywords] = useState([]);
  const [seleccionadas, setSeleccionadas] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  const api = new RecommendationAPI(localStorage.getItem('token'));

  // Obtener keywords disponibles
  useEffect(() => {
    async function cargarKeywords() {
      try {
        setLoading(true);
        const data = await api.obtenerKeywords();
        setKeywords(data.keywords);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    
    cargarKeywords();
  }, []);

  // Guardar preferencias seleccionadas
  const guardarPreferencias = async (keywordIds) => {
    try {
      setLoading(true);
      await api.guardarPreferencias(usuarioId, keywordIds);
      setSeleccionadas(keywordIds);
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setLoading(false);
    }
  };

  return {
    keywords,
    seleccionadas,
    loading,
    error,
    guardarPreferencias
  };
}
```

### 2. Componente: Selector de Keywords (5 items)

```javascript
// components/KeywordSelector.jsx

import React, { useState } from 'react';
import { usePreferencias } from '../hooks/usePreferencias';

export function KeywordSelector({ usuarioId, onPreferenciasGuardadas }) {
  const { keywords, loading, guardarPreferencias } = usePreferencias(usuarioId);
  const [seleccionadas, setSeleccionadas] = useState([]);
  const [saving, setSaving] = useState(false);

  const toggleKeyword = (keywordId) => {
    if (seleccionadas.includes(keywordId)) {
      setSeleccionadas(sel => sel.filter(id => id !== keywordId));
    } else if (seleccionadas.length < 5) {
      setSeleccionadas([...seleccionadas, keywordId]);
    }
  };

  const handleGuardar = async () => {
    if (seleccionadas.length !== 5) {
      alert('Debes seleccionar exactamente 5 temas');
      return;
    }

    setSaving(true);
    const exito = await guardarPreferencias(seleccionadas);
    setSaving(false);

    if (exito) {
      onPreferenciasGuardadas();
    }
  };

  if (loading) return <div className="spinner">Cargando temas...</div>;

  return (
    <div className="keyword-selector">
      <h2>Selecciona tus 5 temas favoritos</h2>
      <p className="subtitle">
        {seleccionadas.length}/5 seleccionados
      </p>

      <div className="keywords-grid">
        {keywords.map(keyword => (
          <button
            key={keyword.id}
            className={`keyword-btn ${
              seleccionadas.includes(keyword.id) ? 'selected' : ''
            }`}
            onClick={() => toggleKeyword(keyword.id)}
            disabled={
              seleccionadas.length === 5 &&
              !seleccionadas.includes(keyword.id)
            }
          >
            <span className="word">{keyword.palabra}</span>
            <span className="freq">{keyword.frecuencia} libros</span>
          </button>
        ))}
      </div>

      <button
        className="btn-primary"
        onClick={handleGuardar}
        disabled={seleccionadas.length !== 5 || saving}
      >
        {saving ? 'Guardando...' : 'Guardar Preferencias'}
      </button>
    </div>
  );
}
```

### 3. Hook Custom para Recomendaciones

```javascript
// hooks/useRecomendaciones.js

import { useState, useEffect } from 'react';
import RecommendationAPI from '../services/api';

export function useRecomendaciones(usuarioId) {
  const [recomendaciones, setRecomendaciones] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [desdeCache, setDesdeCache] = useState(false);

  const api = new RecommendationAPI(localStorage.getItem('token'));

  const cargarRecomendaciones = async (recalcular = false) => {
    try {
      setLoading(true);
      setError(null);

      const data = await api.obtenerRecomendaciones(usuarioId, recalcular);
      
      setRecomendaciones(data.recomendaciones);
      setDesdeCache(data.desde_cache);

      return data.recomendaciones;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setLoading(false);
    }
  };

  // Cargar al montar
  useEffect(() => {
    cargarRecomendaciones();
  }, [usuarioId]);

  return {
    recomendaciones,
    loading,
    error,
    desdeCache,
    cargarRecomendaciones
  };
}
```

### 4. Componente: Tarjeta de Libro Recomendado

```javascript
// components/BookCard.jsx

import React from 'react';

export function BookCard({ libro }) {
  const getScoreColor = (score) => {
    if (score >= 90) return '#10b981'; // green
    if (score >= 75) return '#f59e0b'; // amber
    return '#ef4444'; // red
  };

  return (
    <div className="book-card">
      {/* Portada */}
      {libro.url_imagen && (
        <div className="book-cover">
          <img 
            src={libro.url_imagen}
            alt={libro.titulo}
            onError={(e) => {
              e.target.style.display = 'none';
            }}
          />
        </div>
      )}

      {/* Info */}
      <div className="book-info">
        <h3 className="book-title">{libro.titulo}</h3>
        <p className="book-author">por {libro.autor}</p>

        {/* Score */}
        <div className="book-score">
          <div 
            className="score-badge"
            style={{ backgroundColor: getScoreColor(libro.score_final) }}
          >
            {libro.score_final}
          </div>
          <div className="score-breakdown">
            <span title="Score colaborativo (k-NN)">
              Colab: {libro.score_colaborativo}
            </span>
            <span title="Score por matching de keywords">
              Contenido: {libro.score_contenido}
            </span>
            <span title="Score de popularidad">
              Pop: {libro.score_popularidad}
            </span>
          </div>
        </div>

        {/* Razón */}
        <p className="book-reason">
          💡 {libro.razon}
        </p>

        {/* Keywords match */}
        {libro.keywords_match && libro.keywords_match.length > 0 && (
          <div className="book-keywords">
            {libro.keywords_match.map(kw => (
              <span key={kw} className="keyword-tag">{kw}</span>
            ))}
          </div>
        )}

        {/* CTA */}
        <button className="btn-leer">
          Ver Detalles
        </button>
      </div>
    </div>
  );
}
```

### 5. Página: Mis Recomendaciones

```javascript
// pages/RecomendacionesPage.jsx

import React, { useState } from 'react';
import { useRecomendaciones } from '../hooks/useRecomendaciones';
import { BookCard } from '../components/BookCard';
import { getUsuarioId } from '../utils/auth';

export function RecomendacionesPage() {
  const usuarioId = getUsuarioId();
  const {
    recomendaciones,
    loading,
    error,
    desdeCache,
    cargarRecomendaciones
  } = useRecomendaciones(usuarioId);

  const [recalculando, setRecalculando] = useState(false);

  const handleRecalcular = async () => {
    setRecalculando(true);
    await cargarRecomendaciones(true);
    setRecalculando(false);
  };

  return (
    <div className="recomendaciones-page">
      <header className="page-header">
        <h1>📚 Libros Recomendados para Ti</h1>
        <p className="subtitle">
          Basado en tus intereses y el comportamiento de usuarios similares
        </p>
        
        {desdeCache && (
          <div className="cache-badge">
            ⚡ Cargado desde caché
            <button 
              onClick={handleRecalcular}
              disabled={recalculando}
              className="btn-small"
            >
              {recalculando ? 'Calculando...' : 'Recalcular'}
            </button>
          </div>
        )}
      </header>

      {error && (
        <div className="error-message">
          ✗ {error}
          <button onClick={() => cargarRecomendaciones()}>
            Reintentar
          </button>
        </div>
      )}

      {loading && (
        <div className="loading">
          <div className="spinner"></div>
          <p>Generando recomendaciones personalizadas...</p>
        </div>
      )}

      {recomendaciones.length === 0 && !loading && (
        <div className="empty-state">
          <p>No hay recomendaciones disponibles</p>
          <p className="hint">
            Asegúrate de haber seleccionado tus 5 temas favoritos
          </p>
        </div>
      )}

      <div className="books-grid">
        {recomendaciones.map(libro => (
          <BookCard key={libro.libro_id} libro={libro} />
        ))}
      </div>
    </div>
  );
}
```

---

## Flujo Típico de Usuario

```
┌─────────────────────────────────────────┐
│ 1. Usuario entra a la app               │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 2. GET /keywords/disponibles             │
│    (Cargar lista de 150+ temas)         │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 3. Usuario selecciona 5 temas            │
│    (en orden de preferencia)             │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 4. POST /usuarios/{id}/preferencias      │
│    (Guardar 5 keywords)                  │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 5. GET /recomendaciones/{id}             │
│    (Obtener top 15 libros)              │
│    - k-NN: encontrar 5 usuarios similares│
│    - Cálculos: colaborativo, contenido, │
│      popularidad                         │
│    - Ranking y caché                     │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 6. Mostrar BookCards con:                │
│    - Portada (url_imagen)                │
│    - Título, autor, descripción          │
│    - Score 0-100 desglosado              │
│    - Razón de recomendación              │
│    - Keywords que matchean               │
└─────────────────────────────────────────┘
```

---

## Manejo de Errores

### Casos Common:

```javascript
async function manejarErrores(fn) {
  try {
    return await fn();
  } catch (error) {
    if (error.message.includes('404')) {
      // Usuario no encontrado
      return { error: 'Usuario no existe' };
    }
    
    if (error.message.includes('400')) {
      // Datos inválidos
      return { error: 'Los datos enviados son inválidos' };
    }
    
    if (error.message.includes('No hay preferencias')) {
      // Usuario sin preferencias guardadas
      return { 
        error: 'Primero debes seleccionar 5 temas favoritos',
        redirect: '/setup-preferencias'
      };
    }
    
    // Error genérico
    return { error: 'Error inesperado. Intenta de nuevo' };
  }
}
```

---

## Testing

### Script de Testing Incluido

```bash
# Desde la terminal del proyecto
python app/services/test_recommendations_api.py
```

Valida:
- ✓ Keywords disponibles
- ✓ Guardar preferencias
- ✓ Obtener preferencias
- ✓ Generar recomendaciones
- ✓ Status del modelo
- ✓ Estructura lista para React

### Testing desde React

```javascript
// __tests__/api.test.js

import RecommendationAPI from '../services/api';

describe('RecommendationAPI', () => {
  const api = new RecommendationAPI();

  test('debería obtener keywords', async () => {
    const data = await api.obtenerKeywords();
    expect(data.keywords).toBeDefined();
    expect(data.total).toBeGreaterThan(0);
  });

  test('debería guardar preferencias', async () => {
    const result = await api.guardarPreferencias(1, [1, 5, 12, 8, 23]);
    expect(result.total_guardadas).toBe(5);
  });

  test('debería obtener recomendaciones', async () => {
    const data = await api.obtenerRecomendaciones(1);
    expect(data.recomendaciones).toBeDefined();
    expect(data.recomendaciones[0].score_final).toBeDefined();
  });
});
```

---

## Notas Importantes

1. **CORS**: Si frontend corre en diferente puerto, configurar CORS en FastAPI
2. **Autenticación**: Todos los endpoints requieren token en header `Authorization`
3. **Caché**: Recomendaciones se cachean. Usar `?recalcular=true` para forzar
4. **Imágenes**: Si `url_imagen` es null, mostrar placeholder
5. **Scores**: Valores 0-100, usar colores: verde (>75), amber (50-75), rojo (<50)
6. **Performance**: Datos de respuesta típicamente <5KB

---

## Ejemplo Completo: Setup Inicial

```javascript
// pages/AuthorizedApp.jsx

import React, { useEffect, useState } from 'react';
import { useAuth } from '../hooks/useAuth';
import { KeywordSelector } from '../components/KeywordSelector';
import { RecomendacionesPage } from './RecomendacionesPage';

export function AuthorizedApp() {
  const { usuarioId } = useAuth();
  const [tienePreferencias, setTienePreferencias] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function verificarPreferencias() {
      try {
        const api = new RecommendationAPI(localStorage.getItem('token'));
        const data = await api.obtenerPreferencias(usuarioId);
        setTienePreferencias(data.tiene_preferencias);
      } catch (err) {
        console.error(err);
        setTienePreferencias(false);
      } finally {
        setLoading(false);
      }
    }

    verificarPreferencias();
  }, [usuarioId]);

  if (loading) return <div>Cargando...</div>;

  // Si no tiene preferencias, mostrar selector
  if (!tienePreferencias) {
    return (
      <KeywordSelector 
        usuarioId={usuarioId}
        onPreferenciasGuardadas={() => setTienePreferencias(true)}
      />
    );
  }

  // Si tiene preferencias, mostrar recomendaciones
  return <RecomendacionesPage />;
}
```

---

**¡API lista para consumir desde React! 🚀**
