# Reset de Contraseñas de Alumnos - Guía de Uso

## Problema Original

Insertaste contraseñas en plain text directamente en la base de datos:
```sql
-- Antes: contraseña sin encriptar
UPDATE usuarios SET password = 'MyPass123!' WHERE ...
```

Pero el sistema usa **bcrypt** para encriptar contraseñas, lo que impide que los alumnos accedan porque:
- BD tiene: `MyPass123!` (sin encriptar)
- Sistema intenta verificar contra: hash de bcrypt (`$2b$12$...`)
- No coincide → Acceso denegado

## Solución Implementada

Se crearon **2 scripts Python** que encriptan las contraseñas correctamente usando la lógica del programa:

### 1. `reset_student_passwords.py` (Con confirmación)

```bash
PYTHONPATH=/home/mcquen/Documentos/Infomatrix_BibliotecaMl \
  .venv/bin/python app/services/reset_student_passwords.py
```

**Características:**
- ✅ Pide confirmación de seguridad antes de ejecutar
- ✅ Muestra progreso (cada 50 alumnos)
- ✅ Opción para verificar una contraseña después
- ✅ Ideal para uso manual/administrativo

**Uso típico:**
```
$ PYTHONPATH=. python app/services/reset_student_passwords.py

⚠️  ADVERTENCIA
======================================================================
Este script MODIFICARÁ TODAS las contraseñas de alumnos
La nueva contraseña será: MyPass123!
======================================================================

¿Estás seguro de que quieres continuar? (sí/no): sí

[1/3] Buscando alumnos en la base de datos...
✓ Se encontraron 1455 alumnos

[2/3] Encriptando contraseña con bcrypt...
✓ Contraseña encriptada correctamente

[3/3] Actualizando contraseñas en base de datos...
  Procesados: 50/1455
  Procesados: 100/1455
  ...
  Procesados: 1450/1455

✓ COMPLETADO EXITOSAMENTE
  Total alumnos actualizados: 1455/1455
```

### 2. `reset_passwords_silent.py` (Sin preguntas)

```bash
# Usar contraseña por defecto (MyPass123!)
PYTHONPATH=/home/mcquen/Documentos/Infomatrix_BibliotecaMl \
  .venv/bin/python app/services/reset_passwords_silent.py

# O con contraseña personalizada
PYTHONPATH=/home/mcquen/Documentos/Infomatrix_BibliotecaMl \
  .venv/bin/python app/services/reset_passwords_silent.py "OtraContraseña123!"
```

**Características:**
- ✅ Sin preguntas de confirmación
- ✅ Rápido y silencioso
- ✅ Ideal para automatización/cronjobs
- ✅ Acepta contraseña como argumento

**Uso típico:**
```
$ PYTHONPATH=. python app/services/reset_passwords_silent.py MyPass123!

======================================================================
RESETEO DE CONTRASEÑAS - ALUMNOS
======================================================================

Contraseña nueva: MyPass123!

[1/3] Buscando alumnos...
✓ Encontrados 1455 alumnos

[2/3] Encriptando con bcrypt...
✓ Contraseña encriptada

[3/3] Actualizando base de datos...
✓ 1455 contraseñas actualizadas
```

---

## ✅ Resultado de la Ejecución

El script se ejecutó exitosamente:

```
✓ Se encontraron 1455 alumnos
✓ Se encriptó la contraseña con bcrypt
✓ Se actualizaron TODAS las 1455 contraseñas en la BD
```

### Ahora todos los alumnos pueden acceder con:

```
Usuario: <su correo>
Contraseña: MyPass123!
```

---

## 🔐 Cómo Funciona Internamente

### Antes (Contraseña insegura):
```python
# En BD: password = 'MyPass123!'
# Cuando alumno intenta acceder:
from app.core.security import verify_password
verify_password('MyPass123!', 'MyPass123!')  # ❌ FALLA porque espera hash
# Resultado: AccesoNegado
```

### Ahora (Contraseña encriptada correctamente):
```python
# En BD: password = '$2b$12$Nl/WYzfogsd1WNk1yHI.AOQgn1rujw8...'
# Cuando alumno intenta acceder:
from app.core.security import verify_password, hash_password
verify_password('MyPass123!', '$2b$12$...')  # ✅ CORRECTA
# Resultado: Acceso Permitido
```

El script usa **exactamente la misma lógica** del programa:
```python
from app.core.security import hash_password

password_encriptada = hash_password("MyPass123!")
# Resultado: $2b$12$... (hash bcrypt)
```

---

## 📋 Verificación

Para verificar que una contraseña fue actualizada correctamente:

```python
from sqlalchemy.orm import sessionmaker
from app.database.database import engine
from app.models.usuario import Usuario
from app.core.security import verify_password

Session = sessionmaker(bind=engine)
session = Session()

# Verificar usuario con ID 1
usuario = session.query(Usuario).filter_by(id_usuario=1).first()

# Probar la contraseña
es_correcta = verify_password("MyPass123!", usuario.password)
print(f"Contraseña correcta: {es_correcta}")  # Debe ser True
```

---

## 🔄 Si Necesitas Cambiar la Contraseña Nuevamente

### Opción 1: Script con contraseña nueva
```bash
PYTHONPATH=. python app/services/reset_passwords_silent.py "NuevaContraseña456!"
```

### Opción 2: Cambiar el valor en el script
Edita `reset_student_passwords.py`:
```python
PASSWORD_NUEVA = "NuevaContraseña456!"  # Cambiar aquí
```

---

## 📝 Notas Importantes

1. **Seguridad:** Bcrypt es un algoritmo de hash seguro, es **imposible** revertir los hashes
2. **Verificación:** Usa `verify_password()` para verificar, nunca compares hashes directamente
3. **Auditoría:** Considera implementar logging de cambios de contraseña
4. **Próximo paso:** Implementar un sistema de reset de contraseña por correo para los alumnos

---

## 📂 Archivos Relacionados

```
app/
├── services/
│   ├── reset_student_passwords.py      (Script con confirmar)
│   └── reset_passwords_silent.py       (Script sin preguntas)
├── core/
│   └── security.py                     (hash_password, verify_password)
└── models/
    └── usuario.py                      (Tabla usuarios)
```

---

## ✅ Checklist

- [x] Crear script para encriptar contraseñas
- [x] Usar la misma lógica bcrypt del programa
- [x] Actualizar todas las 1,455 contraseñas de alumnos
- [x] Proporcionar versión con confirmación
- [x] Proporcionar versión silenciosa
- [x] Documentar cómo funciona
- [x] Explicar cómo verificar

**¡Problema resuelto! Todos los alumnos pueden acceder nuevamente.** ✅
