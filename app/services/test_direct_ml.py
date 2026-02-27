"""
Script de Testing Directo (sin servidor HTTP)
Prueba la lógica directamente contra la BD sin necesidad de arrancar uvicorn
"""

from sqlalchemy.orm import sessionmaker
from app.database.database import engine
from app.models.usuario import Usuario
from app.models.keyword import Keyword
from app.models.preferencia_usuario import PreferenciaUsuario
from app.ml.recommendation_engine import RecommendationEngine
from app.ml.training import entrenar_modelo_completo
import random
from datetime import datetime


class DirectTestML:
    """Tests directos contra BD sin servidor HTTP"""
    
    def __init__(self):
        self.Session = sessionmaker(bind=engine)
        self.resultados = []
    
    def log(self, test_nombre: str, estado: bool, mensaje: str):
        """Registra resultado"""
        resultado = {
            'test': test_nombre,
            'estado': 'PASS' if estado else 'FAIL',
            'mensaje': mensaje
        }
        self.resultados.append(resultado)
        
        icon = "✓" if estado else "✗"
        print(f"{icon} {test_nombre}: {mensaje}")
    
    def imprimir_resumen(self):
        """Resumen de tests"""
        print("\n" + "=" * 70)
        print("RESUMEN DE TESTS DIRECTOS (BD)")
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
    
    # ==================== TESTS ====================
    
    def test_obtener_usuario_con_prefs(self):
        """TEST 1: Obtener usuario con preferencias guardadas"""
        print("\n" + "-" * 70)
        print("TEST 1: Usuario con preferencias")
        print("-" * 70)
        
        session = self.Session()
        try:
            # Obtener usuario con preferencias
            usuario = session.query(Usuario).first()
            if not usuario:
                self.log("Usuario con prefs", False, "No hay usuarios")
                return None
            
            prefs = session.query(PreferenciaUsuario).filter(
                PreferenciaUsuario.usuario_id == usuario.id_usuario
            ).count()
            
            if prefs > 0:
                self.log("Usuario con prefs", True, f"Usuario {usuario.id_usuario} con {prefs} prefs")
                return usuario.id_usuario
            else:
                self.log("Usuario con prefs", False, "Usuario sin preferencias")
                return None
        finally:
            session.close()
    
    def test_generar_recomendaciones(self, usuario_id: int) -> bool:
        """TEST 2: Generar recomendaciones para usuario"""
        print("\n" + "-" * 70)
        print(f"TEST 2: Generar recomendaciones (usuario {usuario_id})")
        print("-" * 70)
        
        session = self.Session()
        try:
            engine_rec = RecommendationEngine(session, k_vecinos=5)
            
            recomendaciones = engine_rec.generar_recomendaciones(
                usuario_id,
                limite=15,
                verbose=False
            )
            
            if recomendaciones and len(recomendaciones) > 0:
                self.log(
                    "Generar recomendaciones",
                    True,
                    f"Generadas {len(recomendaciones)} recomendaciones"
                )
                
                # Mostrar las recomendaciones
                print(f"\n  Top 3 libros recomendados:")
                for i, lib in enumerate(recomendaciones[:3], 1):
                    print(f"    {i}. {lib['titulo'][:50]}")
                    print(f"       Score: {lib['score_final']} | Autor: {lib['autor'][:40]}")
                    print(f"       Razón: {lib['razon']}")
                
                return True
            else:
                self.log("Generar recomendaciones", False, "No se generaron recomendaciones")
                return False
        except Exception as e:
            self.log("Generar recomendaciones", False, str(e))
            return False
        finally:
            session.close()
    
    def test_guardar_cache_reconendaciones(self, usuario_id: int) -> bool:
        """TEST 3: Guardar recomendaciones en caché"""
        print("\n" + "-" * 70)
        print("TEST 3: Guardar recomendaciones en caché")
        print("-" * 70)
        
        session = self.Session()
        try:
            engine_rec = RecommendationEngine(session, k_vecinos=5)
            
            recomendaciones = engine_rec.generar_recomendaciones(usuario_id, limite=15)
            
            if not recomendaciones:
                self.log("Guardar caché", False, "No hay recomendaciones")
                return False
            
            n_guardadas = engine_rec.guardar_recomendaciones_cache(usuario_id, recomendaciones)
            
            if n_guardadas == len(recomendaciones):
                self.log(
                    "Guardar caché",
                    True,
                    f"Guardadas {n_guardadas} recomendaciones en scores_libros"
                )
                return True
            else:
                self.log("Guardar caché", False, f"Se guardaron {n_guardadas}, se esperaban {len(recomendaciones)}")
                return False
        except Exception as e:
            self.log("Guardar caché", False, str(e))
            return False
        finally:
            session.close()
    
    def test_obtener_cache_recomendaciones(self, usuario_id: int) -> bool:
        """TEST 4: Obtener recomendaciones del caché"""
        print("\n" + "-" * 70)
        print("TEST 4: Obtener recomendaciones del caché")
        print("-" * 70)
        
        session = self.Session()
        try:
            engine_rec = RecommendationEngine(session, k_vecinos=5)
            
            recomendaciones = engine_rec.obtener_recomendaciones_cache(usuario_id, limite=15)
            
            if recomendaciones and len(recomendaciones) > 0:
                self.log(
                    "Obtener caché",
                    True,
                    f"Obtenidas {len(recomendaciones)} recomendaciones del caché"
                )
                return True
            else:
                self.log("Obtener caché", False, "No hay recomendaciones en caché")
                return False
        except Exception as e:
            self.log("Obtener caché", False, str(e))
            return False
        finally:
            session.close()
    
    def test_estructura_recomendacion(self, usuario_id: int) -> bool:
        """TEST 5: Validar estructura de recomendación"""
        print("\n" + "-" * 70)
        print("TEST 5: Validar estructura de recomendación")
        print("-" * 70)
        
        session = self.Session()
        try:
            engine_rec = RecommendationEngine(session, k_vecinos=5)
            recomendaciones = engine_rec.generar_recomendaciones(usuario_id, limite=1)
            
            if not recomendaciones:
                self.log("Estructura", False, "No hay recomendaciones para validar")
                return False
            
            libro = recomendaciones[0]
            
            campos_requeridos = [
                'libro_id', 'titulo', 'autor', 'url_imagen',
                'score_final', 'score_colaborativo', 'score_contenido',
                'score_popularidad', 'razon', 'keywords_match'
            ]
            
            campos_presentes = all(campo in libro for campo in campos_requeridos)
            
            if campos_presentes:
                self.log(
                    "Estructura",
                    True,
                    f"Libro tiene todos los {len(campos_requeridos)} campos requeridos"
                )
                
                # Detallar estructura
                print(f"\n  Estructura del libro:")
                print(f"    Título: {libro['titulo'][:60]}")
                print(f"    Autor: {libro['autor'][:60]}")
                print(f"    Score Final: {libro['score_final']}/100")
                print(f"    - Colaborativo: {libro['score_colaborativo']}/100")
                print(f"    - Contenido: {libro['score_contenido']}/100")
                print(f"    - Popularidad: {libro['score_popularidad']}/100")
                print(f"    Razón: {libro['razon']}")
                if libro['url_imagen']:
                    print(f"    Imagen: {libro['url_imagen'][:70]}...")
                else:
                    print(f"    Imagen: [No disponible]")
                print(f"    Keywords: {', '.join(libro['keywords_match'][:3])}...")
                
                return True
            else:
                campos_faltantes = [c for c in campos_requeridos if c not in libro]
                self.log("Estructura", False, f"Faltan campos: {campos_faltantes}")
                return False
        except Exception as e:
            self.log("Estructura", False, str(e))
            return False
        finally:
            session.close()
    
    def test_entrenar_modelo(self) -> bool:
        """TEST 6: Entrenar modelo completo"""
        print("\n" + "-" * 70)
        print("TEST 6: Entrenar modelo completo (puede tardar...)")
        print("-" * 70)
        
        session = self.Session()
        try:
            print("   Ejecutando entrenamiento...")
            
            resultado = entrenar_modelo_completo(session, verbose=False)
            
            if resultado['estado'] == 'completado':
                self.log(
                    "Entrenar modelo",
                    True,
                    f"Entrenamiento exitoso: {resultado['usuarios_procesados']} usuarios, "
                    + f"{resultado['scores_generados']} scores"
                )
                
                print(f"\n  Estadísticas del entrenamiento:")
                print(f"    Usuarios procesados: {resultado.get('usuarios_procesados', 0)}")
                print(f"    Libros procesados: {resultado.get('libros_procesados', 0)}")
                print(f"    Scores generados: {resultado.get('scores_generados', 0)}")
                print(f"    Tiempo: {resultado.get('fecha_fin')}")
                
                return True
            else:
                self.log("Entrenar modelo", False, f"Error: {resultado.get('mensaje_error', 'Unknown error')}")
                return False
        except Exception as e:
            self.log("Entrenar modelo", False, str(e))
            return False
        finally:
            session.close()
    
    # ==================== EJECUTOR ====================
    
    def ejecutar_suite_completa(self):
        """Ejecuta todos los tests"""
        print("\n" + "=" * 70)
        print("SUITE COMPLETA DE TESTS - DIRECTOS EN BD")
        print("=" * 70)
        print(f"Inicio: {datetime.now().isoformat()}")
        print("=" * 70)
        
        # Test 1: Obtener usuario
        usuario_id = self.test_obtener_usuario_con_prefs()
        if not usuario_id:
            print("\n✗ No se puede continuar sin usuario")
            self.imprimir_resumen()
            return False
        
        # Test 2: Generar recomendaciones
        exito = self.test_generar_recomendaciones(usuario_id)
        if not exito:
            print("\n✗ No se generaron recomendaciones")
            self.imprimir_resumen()
            return False
        
        # Test 3: Guardar en caché
        self.test_guardar_cache_reconendaciones(usuario_id)
        
        # Test 4: Obtener del caché
        self.test_obtener_cache_recomendaciones(usuario_id)
        
        # Test 5: Validar estructura
        self.test_estructura_recomendacion(usuario_id)
        
        # Test 6: Entrenar (opcional, tarda mucho)
        # Descomentar para prueba completa:
        # self.test_entrenar_modelo()
        
        # Resumen
        self.imprimir_resumen()
        
        print("\n" + "=" * 70)
        print("✓ TESTS COMPLETADOS")
        print("=" * 70)
        
        return True


if __name__ == "__main__":
    # Importar app para inicializar modelos
    from app.main import app
    
    tester = DirectTestML()
    exito = tester.ejecutar_suite_completa()
    
    exit(0 if exito else 1)
