#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Enriquecedor de catálogo bibliotecario con consultas paralelas y guardado progresivo.
Autor: Asistente IA (versión optimizada)
Fecha: 2025
"""

import pandas as pd
import requests
import json
import time
import os
import re
import threading
import concurrent.futures
import signal
import sys
from urllib.parse import quote

# ============================================================
# CONFIGURACIÓN (AJUSTA SEGÚN TUS NECESIDADES)
# ============================================================
CSV_ENTRADA = "libros.csv"
CSV_SALIDA  = "biblioteca_enriquecida.csv"
CACHE_FILE  = "cache2_api.json"
# GOOGLE_API_KEY = "AIzaSyA...tu-clave-aqui"   # <-- PON TU CLAVE AQUÍ (opcional pero recomendado)
USAR_OPEN_LIBRARY_COMO_FALLBACK = True
MAX_WORKERS = 5                 # Número de hilos concurrentes
CHECKPOINT_INTERVAL = 50        # Guardar CSV cada N registros

# ============================================================
# FUNCIONES AUXILIARES (sin cambios importantes)
# ============================================================

def limpiar_isbn(isbn_str):
    if pd.isna(isbn_str) or not isbn_str:
        return None
    limpio = re.sub(r'[^0-9X]', '', str(isbn_str).upper())
    if len(limpio) == 10 or len(limpio) == 13:
        return limpio
    return None

def normalizar_autor(autor_str):
    if pd.isna(autor_str) or not autor_str:
        return ""
    autor = autor_str.strip()
    if ',' in autor:
        partes = autor.split(',', 1)
        apellido = partes[0].strip().title()
        nombre = partes[1].strip().title() if len(partes) > 1 else ""
        return f"{nombre} {apellido}".strip()
    else:
        return ' '.join(p.capitalize() for p in autor.split())

def normalizar_editorial(edit_str):
    if pd.isna(edit_str) or not edit_str:
        return ""
    return ' '.join(p.capitalize() for p in edit_str.split())

def cargar_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def guardar_cache(cache):
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def buscar_google_books(isbn=None, titulo=None, autor=None):
    if isbn:
        query = f"isbn:{isbn}"
    elif titulo and autor:
        query = f"intitle:{quote(titulo)}+inauthor:{quote(autor)}"
    elif titulo:
        query = f"intitle:{quote(titulo)}"
    else:
        return None

    url = f"https://www.googleapis.com/books/v1/volumes?q={query}&maxResults=1"
    # if GOOGLE_API_KEY:
    #     url += f"&key={GOOGLE_API_KEY}"

    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get('totalItems', 0) > 0:
                return data['items'][0].get('volumeInfo', {})
        else:
            print(f"  ⚠️ Google Books error {resp.status_code}")
    except Exception as e:
        print(f"  ⚠️ Excepción en Google Books: {e}")
    return None

def buscar_open_library(isbn=None, titulo=None, autor=None):
    if isbn:
        url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn}&format=json&jscmd=data"
        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                key = f"ISBN:{isbn}"
                if key in data:
                    return transformar_openlib_a_volumeinfo(data[key])
        except:
            pass
    return None

def transformar_openlib_a_volumeinfo(ol_data):
    volume = {}
    if 'title' in ol_data:
        volume['title'] = ol_data['title']
    if 'authors' in ol_data:
        volume['authors'] = [a['name'] for a in ol_data['authors']]
    if 'publishers' in ol_data:
        volume['publisher'] = ol_data['publishers'][0]['name']
    if 'publish_date' in ol_data:
        volume['publishedDate'] = ol_data['publish_date']
    if 'description' in ol_data:
        desc = ol_data['description']
        volume['description'] = desc.get('value', '') if isinstance(desc, dict) else desc
    if 'subjects' in ol_data:
        volume['categories'] = [s['name'] for s in ol_data['subjects']]
    if 'cover' in ol_data:
        volume['imageLinks'] = {'thumbnail': ol_data['cover'].get('small', '')}
    return volume

def extraer_campos_desde_volumeinfo(vol):
    desc = vol.get('description', '')
    if isinstance(desc, dict):
        desc = desc.get('text', '')
    keywords = ', '.join(vol.get('categories', []))
    autores = vol.get('authors', [])
    autor_norm = '; '.join(autores) if autores else ''
    editorial = vol.get('publisher', '')
    fecha_pub = vol.get('publishedDate', '')
    imagen = vol.get('imageLinks', {}).get('thumbnail', '')
    return {
        'resumen': desc,
        'keywords': keywords,
        'autor_normalizado': autor_norm,
        'editorial_normalizada': editorial,
        'fecha_publicacion': fecha_pub,
        'url_imagen': imagen
    }

# ============================================================
# FUNCIÓN QUE PROCESA UNA SOLA FILA (para usar con hilos)
# ============================================================
def procesar_fila(idx, row, cache, lock):
    """Procesa una fila y retorna (idx, datos_nuevos). 
       Si ya estaba en caché, retorna los datos sin consultar."""
    isbn_raw = row.get('isbn/issn', None)
    titulo = row.get('titulo', None)
    autor_raw = row.get('autor', None)

    isbn_limpio = limpiar_isbn(isbn_raw) if pd.notna(isbn_raw) else None

    # Generar clave de caché
    if isbn_limpio:
        cache_key = f"isbn:{isbn_limpio}"
    elif titulo and pd.notna(titulo) and titulo.strip():
        titulo_short = titulo.strip()[:100]
        autor_short = autor_raw.strip()[:50] if pd.notna(autor_raw) else ''
        cache_key = f"title:{titulo_short}|author:{autor_short}"
    else:
        # No se puede buscar
        return idx, {k: '' for k in nuevas_cols}

    # Verificar caché (con lock para lectura segura)
    with lock:
        if cache_key in cache:
            datos = cache[cache_key]
            return idx, datos

    # No está en caché, consultar APIs
    vol = None
    if isbn_limpio:
        vol = buscar_google_books(isbn=isbn_limpio)
        if not vol and USAR_OPEN_LIBRARY_COMO_FALLBACK:
            vol = buscar_open_library(isbn=isbn_limpio)

    if not vol and titulo and pd.notna(titulo) and titulo.strip():
        autor_busqueda = autor_raw if pd.notna(autor_raw) else None
        vol = buscar_google_books(titulo=titulo.strip(), autor=autor_busqueda)

    if vol:
        datos = extraer_campos_desde_volumeinfo(vol)
        print(f"  ✅ {idx}: {vol.get('title', '')[:60]}")
    else:
        datos = {k: '' for k in nuevas_cols}
        print(f"  ❌ {idx}: No encontrado")

    # Guardar en caché (con lock)
    with lock:
        cache[cache_key] = datos
        guardar_cache(cache)   # Guardado inmediato (podría ralentizar, pero seguro)

    return idx, datos

# ============================================================
# PROCESAMIENTO PRINCIPAL CON HILOS Y CHECKPOINTS
# ============================================================
def main():
    print("📚 Iniciando enriquecimiento optimizado...")

    # Cargar caché
    cache = cargar_cache()
    print(f"📦 Caché cargada con {len(cache)} entradas.")

    # Leer CSV de entrada
    try:
        df = pd.read_csv(CSV_ENTRADA, encoding='utf-8')
    except UnicodeDecodeError:
        print("⚠️ Error con utf-8, intentando con latin1...")
        df = pd.read_csv(CSV_ENTRADA, encoding='latin1')

    # Asegurar columnas de salida
    global nuevas_cols
    nuevas_cols = ['resumen', 'keywords', 'autor_normalizado', 'editorial_normalizada', 'url_imagen']
    for col in nuevas_cols:
        if col not in df.columns:
            df[col] = ''

    total = len(df)
    print(f"📄 Total registros: {total}")

    # Lock para acceso seguro a caché y DataFrame
    lock = threading.Lock()
    processed = 0
    checkpoint_counter = 0

    # Manejador de interrupción para guardar antes de salir
    def guardar_y_salir(sig, frame):
        print("\n⏸️  Interrupción recibida. Guardando checkpoint...")
        with lock:
            df.to_csv(CSV_SALIDA, index=False, encoding='utf-8')
            guardar_cache(cache)
        print("✅ Checkpoint guardado. Saliendo.")
        sys.exit(0)

    signal.signal(signal.SIGINT, guardar_y_salir)

    # Usar ThreadPoolExecutor para procesar en paralelo
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Diccionario para mantener los futuros (para posible cancelación)
        future_to_idx = {}
        for idx, row in df.iterrows():
            future = executor.submit(procesar_fila, idx, row, cache, lock)
            future_to_idx[future] = idx

        # Recoger resultados a medida que se completan
        for future in concurrent.futures.as_completed(future_to_idx):
            try:
                idx, datos = future.result()
            except Exception as e:
                print(f"  ⚠️ Error en fila {future_to_idx[future]}: {e}")
                continue

            # Actualizar DataFrame (con lock)
            with lock:
                for col in nuevas_cols:
                    df.at[idx, col] = datos.get(col, '')
                # Normalizar autor/editorial originales
                if pd.notna(df.at[idx, 'autor']):
                    df.at[idx, 'autor_normalizado'] = normalizar_autor(df.at[idx, 'autor'])
                if pd.notna(df.at[idx, 'editorial']):
                    df.at[idx, 'editorial_normalizada'] = normalizar_editorial(df.at[idx, 'editorial'])

            processed += 1
            checkpoint_counter += 1

            # Guardado periódico
            if checkpoint_counter >= CHECKPOINT_INTERVAL:
                with lock:
                    df.to_csv(CSV_SALIDA, index=False, encoding='utf-8')
                    print(f"💾 Checkpoint guardado ({processed}/{total})")
                checkpoint_counter = 0

    # Guardado final
    df.to_csv(CSV_SALIDA, index=False, encoding='utf-8')
    guardar_cache(cache)
    print(f"\n✅ Proceso completado. Archivo final guardado como: {CSV_SALIDA}")

if __name__ == "__main__":
    main()