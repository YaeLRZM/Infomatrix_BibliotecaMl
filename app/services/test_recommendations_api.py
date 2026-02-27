"""
Script de Testing: Prueba completa de todos los endpoints de recomendaciones ML
Valida que la API está lista para consumo desde frontend (React)
"""

import requests
import json
from typing import Dict, List, Optional
from datetime import datetime

# Configuración
API_BASE_URL = "http://localhost:8000/api/v1"
TOKEN = None  # Se obtiene en login


class TestRecommendationAPI:
    """Suite de tests para API de recomendaciones"""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.token = None
        self.headers = {}
        self.resultados = []
    
    def log_resultado(self, test_nombre: str, estado: bool, mensaje: str = "", datos: Dict = None):
        """Registra resultado de test"""
        resultado = {
            'test': test_nombre,
            'estado': 'PASS' if estado else 'FAIL',
            'mensaje': mensaje,
            'timestamp': datetime.now().isoformat()
        }
        self.resultados.append(resultado)
        
        estado_icon = "✓" if estado else "✗"
        print(f"{estado_icon} {test_nombre}: {mensaje}")
        
        if datos:
            print(f"  Datos: {json.dumps(datos, indent=2)[:200]}...")
    
    def imprimir_resumen(self):
        """Imprime resumen de tests"""
        print("\n" + "=" * 70)
        print("RESUMEN DE TESTS")
        print("=" * 70)
        
        total = len(self.resultados)
        passed = sum(1 for r in self.resultados if r['estado'] == 'PASS')
        failed = total - passed
        
        print(f"\nTotal tests: {total}")
        print(f"✓ Passed: {passed}")
        print(f"✗ Failed: {failed}")
        print(f"Porcentaje: {(passed/total*100):.1f}%")
        
        if failed > 0:
            print("\n--- TESTS FALLIDOS ---")
            for r in self.resultados:
                if r['estado'] == 'FAIL':
                    print(f"  ✗ {r['test']}: {r['mensaje']}")
    
    # ==================== TESTS ====================
    
    def test_1_obtener_keywords(self) -> Optional[List[Dict]]:
        """TEST 1: GET /keywords/disponibles"""
        print("\n" + "-" * 70)
        print("TEST 1: Obtener keywords disponibles")
        print("-" * 70)
        
        try:
            url = f"{self.base_url}/keywords/disponibles"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                self.log_resultado(
                    "GET /keywords/disponibles",
                    False,
                    f"Status {response.status_code}: {response.text}"
                )
                return None
            
            datos = response.json()
            total = datos.get('total', 0)
            keywords = datos.get('keywords', [])
            
            if total > 0 and len(keywords) > 0:
                self.log_resultado(
                    "GET /keywords/disponibles",
                    True,
                    f"Obtenidas {total} keywords",
                    {'total': total, 'sample': keywords[0]}
                )
                return keywords
            else:
                self.log_resultado(
                    "GET /keywords/disponibles",
                    False,
                    "No hay keywords en el sistema"
                )
                return None
                
        except Exception as e:
            self.log_resultado(
                "GET /keywords/disponibles",
                False,
                f"Error: {str(e)}"
            )
            return None
    
    def test_2_guardar_preferencias(self, usuario_id: int, keywords: List[Dict]) -> bool:
        """TEST 2: POST /usuarios/{id}/preferencias"""
        print("\n" + "-" * 70)
        print(f"TEST 2: Guardar preferencias para usuario {usuario_id}")
        print("-" * 70)
        
        try:
            # Seleccionar 5 keywords aleatorios
            import random
            if len(keywords) < 5:
                self.log_resultado(
                    "POST /usuarios/{id}/preferencias",
                    False,
                    f"No hay suficientes keywords ({len(keywords)} < 5)"
                )
                return False
            
            keywords_seleccionados = random.sample(keywords, 5)
            keyword_ids = [k['id'] for k in keywords_seleccionados]
            
            url = f"{self.base_url}/usuarios/{usuario_id}/preferencias"
            payload = {"keyword_ids": keyword_ids}
            
            response = requests.post(
                url,
                json=payload,
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code != 201:
                self.log_resultado(
                    "POST /usuarios/{id}/preferencias",
                    False,
                    f"Status {response.status_code}: {response.text}"
                )
                return False
            
            datos = response.json()
            guardadas = datos.get('total_guardadas', 0)
            
            if guardadas == 5:
                keywords_response = datos.get('keywords', [])
                self.log_resultado(
                    "POST /usuarios/{id}/preferencias",
                    True,
                    f"Preferencias guardadas para usuario {usuario_id}",
                    {
                        'usuario_id': usuario_id,
                        'total_guardadas': guardadas,
                        'sample': keywords_response[0] if keywords_response else None
                    }
                )
                return True
            else:
                self.log_resultado(
                    "POST /usuarios/{id}/preferencias",
                    False,
                    f"Se guardaron {guardadas} preferencias, se esperaban 5"
                )
                return False
                
        except Exception as e:
            self.log_resultado(
                "POST /usuarios/{id}/preferencias",
                False,
                f"Error: {str(e)}"
            )
            return False
    
    def test_3_obtener_preferencias(self, usuario_id: int) -> bool:
        """TEST 3: GET /usuarios/{id}/preferencias"""
        print("\n" + "-" * 70)
        print(f"TEST 3: Obtener preferencias del usuario {usuario_id}")
        print("-" * 70)
        
        try:
            url = f"{self.base_url}/usuarios/{usuario_id}/preferencias"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                self.log_resultado(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    f"Status {response.status_code}: {response.text}"
                )
                return False
            
            datos = response.json()
            tiene_prefs = datos.get('tiene_preferencias', False)
            total = datos.get('total', 0)
            
            if tiene_prefs and total == 5:
                prefs = datos.get('preferencias', [])
                self.log_resultado(
                    "GET /usuarios/{id}/preferencias",
                    True,
                    f"Usuario tiene {total} preferencias",
                    {'usuario_id': usuario_id, 'sample': prefs[0] if prefs else None}
                )
                return True
            else:
                self.log_resultado(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    f"Usuario no tiene 5 preferencias (tiene {total})"
                )
                return False
                
        except Exception as e:
            self.log_resultado(
                "GET /usuarios/{id}/preferencias",
                False,
                f"Error: {str(e)}"
            )
            return False
    
    def test_4_obtener_recomendaciones(self, usuario_id: int) -> Optional[List[Dict]]:
        """TEST 4: GET /recomendaciones/{id}"""
        print("\n" + "-" * 70)
        print(f"TEST 4: Obtener recomendaciones para usuario {usuario_id}")
        print("-" * 70)
        
        try:
            url = f"{self.base_url}/recomendaciones/{usuario_id}"
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code != 200:
                self.log_resultado(
                    "GET /recomendaciones/{id}",
                    False,
                    f"Status {response.status_code}: {response.text}"
                )
                return None
            
            datos = response.json()
            total = datos.get('total', 0)
            recomendaciones = datos.get('recomendaciones', [])
            
            if total > 0:
                # Verificar estructura de cada recomendación
                primer_libro = recomendaciones[0] if recomendaciones else {}
                
                campos_requeridos = [
                    'libro_id', 'titulo', 'autor', 'url_imagen',
                    'score_final', 'score_colaborativo', 'score_contenido',
                    'score_popularidad', 'razon'
                ]
                
                campos_present = all(campo in primer_libro for campo in campos_requeridos)
                
                if campos_present:
                    self.log_resultado(
                        "GET /recomendaciones/{id}",
                        True,
                        f"Obtenidas {total} recomendaciones con estructura correcta",
                        {
                            'usuario_id': usuario_id,
                            'total_recomendaciones': total,
                            'score_final': primer_libro.get('score_final'),
                            'razon': primer_libro.get('razon'),
                            'desde_cache': datos.get('desde_cache')
                        }
                    )
                    return recomendaciones
                else:
                    self.log_resultado(
                        "GET /recomendaciones/{id}",
                        False,
                        f"Estructura incompleta. Faltan campos: {[c for c in campos_requeridos if c not in primer_libro]}"
                    )
                    return None
            else:
                self.log_resultado(
                    "GET /recomendaciones/{id}",
                    False,
                    "No se generaron recomendaciones"
                )
                return None
                
        except Exception as e:
            self.log_resultado(
                "GET /recomendaciones/{id}",
                False,
                f"Error: {str(e)}"
            )
            return None
    
    def test_5_obtener_status_ml(self) -> bool:
        """TEST 5: GET /ml/status"""
        print("\n" + "-" * 70)
        print("TEST 5: Obtener status del modelo ML")
        print("-" * 70)
        
        try:
            url = f"{self.base_url}/ml/status"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                self.log_resultado(
                    "GET /ml/status",
                    False,
                    f"Status {response.status_code}: {response.text}"
                )
                return False
            
            datos = response.json()
            estado = datos.get('estado')
            
            if estado in ['completado', 'en_progreso', 'error', 'nunca_entrenado']:
                self.log_resultado(
                    "GET /ml/status",
                    True,
                    f"Status obtenido: {estado}",
                    {
                        'estado': estado,
                        'libros_procesados': datos.get('libros_procesados'),
                        'usuarios_procesados': datos.get('usuarios_procesados'),
                        'siguiente_entrenamiento': datos.get('siguiente_entrenamiento')
                    }
                )
                return True
            else:
                self.log_resultado(
                    "GET /ml/status",
                    False,
                    f"Estado desconocido: {estado}"
                )
                return False
                
        except Exception as e:
            self.log_resultado(
                "GET /ml/status",
                False,
                f"Error: {str(e)}"
            )
            return False
    
    def test_6_validar_responses_react(self, recomendaciones: List[Dict]) -> bool:
        """TEST 6: Validar que responses son consumibles desde React"""
        print("\n" + "-" * 70)
        print("TEST 6: Validar respuesta para consumo React")
        print("-" * 70)
        
        if not recomendaciones:
            self.log_resultado(
                "Validar estructura React",
                False,
                "No hay recomendaciones para validar"
            )
            return False
        
        try:
            # Verificar que cada libro tiene lo que React necesita
            libro = recomendaciones[0]
            
            campos_react = {
                'libro_id': int,
                'titulo': str,
                'autor': str,
                'url_imagen': (str, type(None)),
                'score_final': (int, float),
                'razon': str,
                'keywords_match': list
            }
            
            validaciones = []
            for campo, tipo_esperado in campos_react.items():
                valor = libro.get(campo)
                valido = isinstance(valor, tipo_esperado) if isinstance(tipo_esperado, tuple) else isinstance(valor, tipo_esperado)
                validaciones.append((campo, valido))
            
            todos_validos = all(v[1] for v in validaciones)
            
            if todos_validos:
                self.log_resultado(
                    "Validar estructura React",
                    True,
                    "Respuesta lista para consumir desde React",
                    {
                        'campos': list(campos_react.keys()),
                        'sample_libro': {
                            'titulo': libro.get('titulo'),
                            'autor': libro.get('autor'),
                            'score': libro.get('score_final'),
                            'imagen': 'presente' if libro.get('url_imagen') else 'ausente'
                        }
                    }
                )
                return True
            else:
                campos_invalidos = [c for c, v in validaciones if not v]
                self.log_resultado(
                    "Validar estructura React",
                    False,
                    f"Campos con tipo incorrecto: {campos_invalidos}"
                )
                return False
                
        except Exception as e:
            self.log_resultado(
                "Validar estructura React",
                False,
                f"Error: {str(e)}"
            )
            return False
    
    # ==================== EJECUTOR ====================
    
    def ejecutar_suite_completa(self, usuario_id: int = 1):
        """Ejecuta suite completa de tests"""
        print("\n" + "=" * 70)
        print("SUITE COMPLETA DE TESTS - API RECOMENDACIONES")
        print("=" * 70)
        print(f"Servidor API: {self.base_url}")
        print(f"Usuario de prueba: {usuario_id}")
        print("=" * 70)
        
        # Test 1: Obtener keywords
        keywords = self.test_1_obtener_keywords()
        if not keywords:
            print("\n✗ No se pueden continuar sin keywords")
            self.imprimir_resumen()
            return False
        
        # Test 2: Guardar preferencias
        exito_prefs = self.test_2_guardar_preferencias(usuario_id, keywords)
        if not exito_prefs:
            print("\n✗ No se pudieron guardar preferencias")
            self.imprimir_resumen()
            return False
        
        # Test 3: Obtener preferencias guardadas
        exito_get_prefs = self.test_3_obtener_preferencias(usuario_id)
        if not exito_get_prefs:
            print("\n⚠ Advertencia: No se pudieron obtener preferencias")
        
        # Test 4: Obtener recomendaciones
        recomendaciones = self.test_4_obtener_recomendaciones(usuario_id)
        if not recomendaciones:
            print("\n✗ No se pudieron generar recomendaciones")
            self.imprimir_resumen()
            return False
        
        # Test 5: Status ML
        self.test_5_obtener_status_ml()
        
        # Test 6: Validar para React
        self.test_6_validar_responses_react(recomendaciones)
        
        # Mostrar recomendación detallada
        self._mostrar_recomendacion_detallada(recomendaciones[0])
        
        # Resumen
        self.imprimir_resumen()
        
        return True
    
    def _mostrar_recomendacion_detallada(self, libro: Dict):
        """Muestra detalle de un libro recomendado"""
        print("\n" + "=" * 70)
        print("DETALLE DE RECOMENDACIÓN (FORMATO REACT)")
        print("=" * 70)
        
        print(f"\n📚 Título: {libro.get('titulo')}")
        print(f"👤 Autor: {libro.get('autor')}")
        print(f"⭐ Score Final: {libro.get('score_final')}/100")
        print(f"  └─ Colaborativo: {libro.get('score_colaborativo')}/100")
        print(f"  └─ Contenido: {libro.get('score_contenido')}/100")
        print(f"  └─ Popularidad: {libro.get('score_popularidad')}/100")
        print(f"💡 Razón: {libro.get('razon')}")
        
        keywords = libro.get('keywords_match', [])
        if keywords:
            print(f"🏷️  Keywords match: {', '.join(keywords)}")
        
        if libro.get('url_imagen'):
            print(f"🖼️  Portada: {libro.get('url_imagen')[:80]}...")
        
        print()


def main():
    """Ejecuta tests"""
    tester = TestRecommendationAPI()
    
    try:
        # Ejecutar suite de tests
        exito = tester.ejecutar_suite_completa(usuario_id=1)
        
        if exito:
            print("\n" + "=" * 70)
            print("✓ API LISTA PARA CONSUMO DESDE REACT")
            print("=" * 70)
        else:
            print("\n✗ Hay problemas en la API")
        
    except Exception as e:
        print(f"\n✗ Error fatal: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
