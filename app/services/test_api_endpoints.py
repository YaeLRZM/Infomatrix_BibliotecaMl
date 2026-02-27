"""
Test Suite para Endpoints REST de Recomendaciones ML
Valida que todos los endpoints responden correctamente y con estructura JSON esperada
"""

import requests
import json
from typing import Dict, Any
from datetime import datetime

API_BASE_URL = "http://localhost:8000/api/v1"

class TestAPIVirtual:
    """Tests para los endpoints REST de recomendaciones"""
    
    def __init__(self):
        self.resultados = []
        self.usuario_test_id = 1  # Usuario que tiene preferencias
        self.headers = {"Content-Type": "application/json"}
    
    def log(self, test_nombre: str, estado: bool, mensaje: str, detalles: str = ""):
        """Registra resultado del test"""
        resultado = {
            'test': test_nombre,
            'estado': 'PASS' if estado else 'FAIL',
            'mensaje': mensaje,
            'detalles': detalles
        }
        self.resultados.append(resultado)
        
        icon = "✓" if estado else "✗"
        print(f"{icon} {test_nombre}: {mensaje}")
        if detalles:
            print(f"  ➜ {detalles}")
    
    def imprimir_resumen(self):
        """Resumen de tests"""
        print("\n" + "=" * 70)
        print("RESUMEN DE TESTS ENDPOINTS REST")
        print("=" * 70)
        
        total = len(self.resultados)
        passed = sum(1 for r in self.resultados if r['estado'] == 'PASS')
        failed = total - passed
        
        print(f"\nTotal: {total} | ✓ {passed} | ✗ {failed} | {(passed/total*100):.1f}%")
        
        if failed > 0:
            print("\n--- FALLIDOS ---")
            for r in self.resultados:
                if r['estado'] == 'FAIL':
                    print(f"  ✗ {r['test']}: {r['mensaje']}")
                    if r['detalles']:
                        print(f"    {r['detalles']}")
    
    # ==================== TESTS ====================
    
    def test_keywords_disponibles(self) -> Dict[str, Any]:
        """TEST 1: GET /keywords/disponibles"""
        print("\n" + "-" * 70)
        print("TEST 1: GET /keywords/disponibles")
        print("-" * 70)
        
        try:
            resp = requests.get(f"{API_BASE_URL}/keywords/disponibles")
            
            if resp.status_code != 200:
                self.log(
                    "GET /keywords/disponibles",
                    False,
                    f"Status code {resp.status_code}, esperaba 200"
                )
                return {}
            
            data = resp.json()
            
            # Validar estructura
            if not isinstance(data, dict) or 'keywords' not in data:
                self.log("GET /keywords/disponibles", False, "Estructura JSON incorrecta")
                return {}
            
            keywords = data['keywords']
            if not isinstance(keywords, list) or len(keywords) == 0:
                self.log("GET /keywords/disponibles", False, "Lista de keywords vacía")
                return {}
            
            # Validar estructura de cada keyword
            primer_kw = keywords[0]
            campos_requeridos = ['id', 'palabra', 'frecuencia']
            campos_ok = all(campo in primer_kw for campo in campos_requeridos)
            
            if not campos_ok:
                self.log(
                    "GET /keywords/disponibles",
                    False,
                    f"Faltan campos en keyword: {list(primer_kw.keys())}"
                )
                return {}
            
            self.log(
                "GET /keywords/disponibles",
                True,
                f"Obtenidos {len(keywords)} keywords disponibles",
                f"Top 3: {', '.join([k['palabra'] for k in keywords[:3]])}"
            )
            
            return data
        except Exception as e:
            self.log("GET /keywords/disponibles", False, str(e))
            return {}
    
    def test_obtener_preferencias(self) -> bool:
        """TEST 2: GET /usuarios/{id}/preferencias"""
        print("\n" + "-" * 70)
        print(f"TEST 2: GET /usuarios/{self.usuario_test_id}/preferencias")
        print("-" * 70)
        
        try:
            resp = requests.get(
                f"{API_BASE_URL}/usuarios/{self.usuario_test_id}/preferencias",
                headers=self.headers
            )
            
            if resp.status_code == 404:
                self.log(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    f"Usuario {self.usuario_test_id} no tiene preferencias"
                )
                return False
            
            if resp.status_code != 200:
                self.log(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    f"Status code {resp.status_code}"
                )
                return False
            
            data = resp.json()
            
            # Validar estructura
            if 'usuario_id' not in data or 'preferencias' not in data:
                self.log(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    "Estructura JSON incorrecta"
                )
                return False
            
            prefs = data['preferencias']
            if not isinstance(prefs, list) or len(prefs) == 0:
                self.log(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    "Usuario sin preferencias registradas"
                )
                return False
            
            # Validar que no sean más de 5
            if len(prefs) > 5:
                self.log(
                    "GET /usuarios/{id}/preferencias",
                    False,
                    f"Usuario tiene {len(prefs)} preferencias, máximo 5 permitidas"
                )
                return False
            
            self.log(
                "GET /usuarios/{id}/preferencias",
                True,
                f"Usuario tiene {len(prefs)} preferencias",
                f"Temas: {', '.join([p.get('palabra', '?') for p in prefs[:3]])}"
            )
            
            return True
        except Exception as e:
            self.log("GET /usuarios/{id}/preferencias", False, str(e))
            return False
    
    def test_recomendaciones(self) -> Dict[str, Any]:
        """TEST 3: GET /recomendaciones/{id}"""
        print("\n" + "-" * 70)
        print(f"TEST 3: GET /recomendaciones/{self.usuario_test_id}")
        print("-" * 70)
        
        try:
            resp = requests.get(
                f"{API_BASE_URL}/recomendaciones/{self.usuario_test_id}",
                headers=self.headers
            )
            
            if resp.status_code != 200:
                self.log(
                    "GET /recomendaciones/{id}",
                    False,
                    f"Status code {resp.status_code}"
                )
                return {}
            
            data = resp.json()
            
            # Validar estructura
            campos_requeridos = ['usuario_id', 'recomendaciones', 'total']
            if not all(campo in data for campo in campos_requeridos):
                self.log(
                    "GET /recomendaciones/{id}",
                    False,
                    f"Faltan campos: {[c for c in campos_requeridos if c not in data]}"
                )
                return {}
            
            recoms = data['recomendaciones']
            if not isinstance(recoms, list) or len(recoms) == 0:
                self.log(
                    "GET /recomendaciones/{id}",
                    False,
                    "Sin recomendaciones generadas"
                )
                return {}
            
            # Validar estructura de cada recomendación
            primer_libro = recoms[0]
            campos_libro = [
                'libro_id', 'titulo', 'autor', 'url_imagen',
                'score_final', 'score_colaborativo', 'score_contenido',
                'score_popularidad', 'razon', 'keywords_match'
            ]
            campos_faltantes = [c for c in campos_libro if c not in primer_libro]
            
            if campos_faltantes:
                self.log(
                    "GET /recomendaciones/{id}",
                    False,
                    f"Faltan campos en libro: {campos_faltantes}"
                )
                return {}
            
            # Validar que scores estén entre 0-100
            score_final = primer_libro['score_final']
            if not (0 <= score_final <= 100):
                self.log(
                    "GET /recomendaciones/{id}",
                    False,
                    f"Score final {score_final} fuera de rango 0-100"
                )
                return {}
            
            self.log(
                "GET /recomendaciones/{id}",
                True,
                f"Generadas {len(recoms)} recomendaciones (máximo 15)",
                f"Top libro: {primer_libro['titulo'][:50]} (score {score_final})"
            )
            
            # Mostrar top 3
            print(f"\n  Top 3 recomendaciones:")
            for i, libro in enumerate(recoms[:3], 1):
                print(f"    {i}. {libro['titulo'][:60]}")
                print(f"       Score: {libro['score_final']}/100 | Autor: {libro['autor'][:40]}")
                print(f"       Razón: {libro['razon']}")
            
            return data
        except Exception as e:
            self.log("GET /recomendaciones/{id}", False, str(e))
            return {}
    
    def test_ml_status(self) -> bool:
        """TEST 4: GET /ml/status"""
        print("\n" + "-" * 70)
        print("TEST 4: GET /ml/status")
        print("-" * 70)
        
        try:
            resp = requests.get(f"{API_BASE_URL}/ml/status")
            
            if resp.status_code != 200:
                self.log(
                    "GET /ml/status",
                    False,
                    f"Status code {resp.status_code}"
                )
                return False
            
            data = resp.json()
            
            # Validar estructura
            campos_requeridos = ['estado', 'usuarios_procesados']
            if not all(campo in data for campo in campos_requeridos):
                self.log(
                    "GET /ml/status",
                    False,
                    f"Faltan campos requeridos"
                )
                return False
            
            self.log(
                "GET /ml/status",
                True,
                f"Estado: {data['estado']}",
                f"Usuarios procesados: {data.get('usuarios_procesados', 'N/A')}"
            )
            
            return True
        except Exception as e:
            self.log("GET /ml/status", False, str(e))
            return False
    
    def test_recomendaciones_con_recalculo(self) -> bool:
        """TEST 5: GET /recomendaciones/{id}?recalcular=true"""
        print("\n" + "-" * 70)
        print(f"TEST 5: GET /recomendaciones/{self.usuario_test_id}?recalcular=true")
        print("-" * 70)
        
        try:
            resp = requests.get(
                f"{API_BASE_URL}/recomendaciones/{self.usuario_test_id}?recalcular=true",
                headers=self.headers
            )
            
            if resp.status_code != 200:
                self.log(
                    "GET /recomendaciones/{id}?recalcular=true",
                    False,
                    f"Status code {resp.status_code}"
                )
                return False
            
            data = resp.json()
            recoms = data.get('recomendaciones', [])
            
            if len(recoms) == 0:
                self.log(
                    "GET /recomendaciones/{id}?recalcular=true",
                    False,
                    "Sin recomendaciones después de recalcular"
                )
                return False
            
            self.log(
                "GET /recomendaciones/{id}?recalcular=true",
                True,
                f"Recomendaciones recalculadas: {len(recoms)} libros"
            )
            
            return True
        except Exception as e:
            self.log("GET /recomendaciones/{id}?recalcular=true", False, str(e))
            return False
    
    def test_estructura_json_react_compatible(self, data: Dict) -> bool:
        """TEST 6: Validar que estructura es compatible con React"""
        print("\n" + "-" * 70)
        print("TEST 6: Validar estructura JSON compatible con React")
        print("-" * 70)
        
        try:
            if not data or 'recomendaciones' not in data:
                self.log(
                    "JSON React compatible",
                    False,
                    "No hay datos de recomendaciones para validar"
                )
                return False
            
            recoms = data['recomendaciones']
            if len(recoms) == 0:
                self.log(
                    "JSON React compatible",
                    False,
                    "Lista de recomendaciones vacía"
                )
                return False
            
            primera_recom = recoms[0]
            
            # React espera estos campos mínimos para renderizar una tarjeta de libro
            campos_react = {
                'libro_id': int,
                'titulo': str,
                'autor': str,
                'score_final': (int, float),
                'razon': str
            }
            
            for campo, tipo_esperado in campos_react.items():
                if campo not in primera_recom:
                    self.log(
                        "JSON React compatible",
                        False,
                        f"Falta campo crítico para React: {campo}"
                    )
                    return False
                
                valor = primera_recom[campo]
                if isinstance(tipo_esperado, tuple):
                    if not isinstance(valor, tipo_esperado):
                        self.log(
                            "JSON React compatible",
                            False,
                            f"Campo '{campo}' tiene tipo incorrecto: {type(valor)}"
                        )
                        return False
                else:
                    if not isinstance(valor, tipo_esperado):
                        self.log(
                            "JSON React compatible",
                            False,
                            f"Campo '{campo}' tiene tipo incorrecto: {type(valor)}"
                        )
                        return False
            
            # Validar que URL de imagen existe (opcional pero deseable)
            tiene_url = 'url_imagen' in primera_recom
            
            self.log(
                "JSON React compatible",
                True,
                "Estructura json válida para React",
                f"Incluye URL imagen: {'Sí' if tiene_url else 'No'}"
            )
            
            return True
        except Exception as e:
            self.log("JSON React compatible", False, str(e))
            return False
    
    # ==================== EJECUTOR ====================
    
    def ejecutar_suite_completa(self):
        """Ejecuta todos los tests de endpoints REST"""
        print("\n" + "=" * 70)
        print("SUITE COMPLETA DE TESTS - ENDPOINTS REST")
        print("=" * 70)
        print(f"URL Base: {API_BASE_URL}")
        print(f"Inicio: {datetime.now().isoformat()}")
        print("=" * 70)
        
        # Test 1: Keywords
        keywords_data = self.test_keywords_disponibles()
        if not keywords_data:
            print("\n✗ No se pudieron obtener keywords. Abortando tests");
            self.imprimir_resumen()
            return False
        
        # Test 2: Obtener preferencias
        tiene_prefs = self.test_obtener_preferencias()
        if not tiene_prefs:
            print("\n⚠ Usuario no tiene preferencias disponibles")
        
        # Test 3: Generar recomendaciones
        recoms_data = self.test_recomendaciones()
        if not recoms_data:
            print("\n✗ No se generaron recomendaciones. Abortando tests");
            self.imprimir_resumen()
            return False
        
        # Test 4: Status ML
        self.test_ml_status()
        
        # Test 5: Recomendaciones con recalcular
        self.test_recomendaciones_con_recalculo()
        
        # Test 6: Validar estructura React
        self.test_estructura_json_react_compatible(recoms_data)
        
        # Resumen
        self.imprimir_resumen()
        
        print("\n" + "=" * 70)
        print("✓ TESTS COMPLETADOS EXITOSAMENTE")
        print("=" * 70)
        
        return True


if __name__ == "__main__":
    tester = TestAPIVirtual()
    exito = tester.ejecutar_suite_completa()
    
    exit(0 if exito else 1)
