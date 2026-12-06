# Infraestructura de pruebas de integración — A7c

**Proyecto:** ViajaYa

**Autor:** Brayan

**Rama:** feat/a7c-postgres-integration-tests

## 1. Objetivo

Implementar una infraestructura reutilizable de pruebas de integración con PostgreSQL 16 que permita verificar las reglas de negocio del backend utilizando una base de datos real, aislada de los entornos de desarrollo y producción.

## 2. Tecnologías utilizadas

- Python 3.12.
- PostgreSQL 16.
- Docker.
- SQLAlchemy.
- Alembic.
- Pytest.
- pytest-cov 7.1.0.
- Ruff.
- GitHub Actions.

## 3. Estructura de archivos

- `tests/integration/conftest.py`: fixtures de conexión, datos ficticios y escenarios de venta.
- `tests/integration/test_database.py`: pruebas de infraestructura.
- `tests/integration/test_seed.py`: validación de datos ficticios.
- `tests/integration/test_compra_service.py`: pruebas del servicio de compras.
- `tests/integration/test_cancelacion_service.py`: pruebas de cancelaciones y reembolsos.
- `tests/integration/test_pago_service.py`: pruebas de pago único, doble pago e idempotencia.
- `tests/integration/test_asistente_cupo.py`: pruebas de cupo concurrente del asistente.
- `tests/integration/test_asistente_uso.py`: pruebas de purga de uso del asistente.
- `tests/integration/test_aislamiento.py`: pruebas de aislamiento entre conexiones.
- `requirements-dev.txt`: dependencias de desarrollo y pruebas.
- `requirements-test.txt`: archivo de compatibilidad con las instrucciones anteriores.
- `pyproject.toml`: registro del marcador integration.
- `.github/workflows/ci.yml`: automatización de pruebas con PostgreSQL.

## 4. Configuración local

Iniciar Docker Desktop y ejecutar desde PowerShell:

```powershell
docker run --name viajaya-db-test -e POSTGRES_USER=viajaya_test -e POSTGRES_PASSWORD=viajaya_test_local -e POSTGRES_DB=viajaya_test -p 127.0.0.1:5434:5432 -d postgres:16
```

Si el contenedor ya existe, utilizar:

```powershell
docker start viajaya-db-test
```

Verificar disponibilidad:

```powershell
docker exec viajaya-db-test pg_isready -U viajaya_test -d viajaya_test
```

Desde la carpeta backend, activar el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instalar dependencias:

```powershell
python -m pip install -r requirements-dev.txt
python -m pip check
```

Configurar las variables de entorno exclusivamente para la sesión de pruebas:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://viajaya_test:viajaya_test_local@127.0.0.1:5434/viajaya_test"
$env:TEST_DATABASE_URL = $env:DATABASE_URL
```

Verificar el destino antes de ejecutar las migraciones:

```powershell
python -c "from app.core.config import settings; from sqlalchemy.engine import make_url; u=make_url(settings.database_url); assert (u.host,u.port,u.database)==('127.0.0.1',5434,'viajaya_test'); print('Base de pruebas verificada')"
```

Aplicar migraciones únicamente si la comprobación anterior es satisfactoria:

```powershell
python -m alembic upgrade head
```

Las credenciales anteriores son ficticias y corresponden exclusivamente al entorno local de pruebas.

## 5. Fixtures disponibles

| Fixture | Responsabilidad |
|---|---|
| test_database_url | Validar la conexión de pruebas. |
| postgres_engine | Administrar el motor PostgreSQL. |
| db | Proporcionar una conexión con rollback automático. |
| usuario_cliente | Crear un cliente ficticio. |
| usuario_admin | Crear un administrador ficticio. |
| ruta | Crear una ruta. |
| bus | Crear un bus. |
| conductor | Crear un conductor. |
| sillas | Crear las sillas del bus. |
| viaje | Crear un viaje futuro. |
| escenario_compra | Agrupar los datos necesarios para ventas. |
| crear_compra | Generar compras pendientes o pagadas. |
| compra_pendiente | Proporcionar una compra pendiente. |
| compra_pagada | Proporcionar una compra pagada. |
| conexiones_independientes | Proporcionar dos conexiones PostgreSQL independientes. |

## 6. Ejemplo de utilización

Crear las nuevas pruebas dentro de `tests/integration/`.

```python
import pytest

from app.services.venta import compra_service

pytestmark = pytest.mark.integration


def test_ejemplo_compra(db, compra_pendiente):
    resultado = compra_service.detalle(
        db,
        compra_pendiente["id_compra"],
        compra_pendiente["id_usuario"],
    )

    assert resultado["estado"] == "PENDIENTE"
```

La fixture db revierte las modificaciones al finalizar la prueba, siempre que se utilice la transacción proporcionada y no se ejecute un commit explícito.

## 7. Ejecución de pruebas

Pruebas existentes sin integración:

```powershell
python -m pytest -v -m "not integration"
```

Pruebas de integración:

```powershell
python -m pytest tests/integration -v
```

Medición de cobertura:

```powershell
python -m pytest tests/integration -v --cov=app.services.venta.compra_service --cov=app.services.venta.cancelacion_service --cov-report=term-missing --cov-fail-under=71
```

Validación individual:

```powershell
python -m coverage report --include="*/compra_service.py" --fail-under=71
python -m coverage report --include="*/cancelacion_service.py" --fail-under=71
```

Validación estática:

```powershell
python -m ruff check app tests scripts alembic
```

## 8. Resultados locales

Resultados obtenidos después de sincronizar la rama con develop, commit base `135a6f6`.

| Categoría | Aprobadas |
|---|---:|
| Pruebas existentes | 213 |
| Infraestructura PostgreSQL | 5 |
| Datos ficticios | 8 |
| Servicio de compras | 6 |
| Servicio de cancelaciones | 6 |
| Aislamiento entre conexiones | 4 |
| Total | 242 |

### Cobertura de sentencias

| Servicio | Sentencias cubiertas | Cobertura |
|---|---:|---:|
| compra_service.py | 20/20 | 100 % |
| cancelacion_service.py | 33/35 | 94,29 % |
| Total | 53/55 | 96,36 % |

Ambos servicios superan individualmente el criterio de aceptación de cobertura superior al 70 %.

### Verificaciones adicionales

- Ruff: aprobado.
- Alembic check: sin operaciones de actualización pendientes.
- Pruebas fallidas: 0.
- Advertencias: 12 advertencias de obsolescencia del adaptador de fechas de SQLite, provenientes de las pruebas existentes de límites de reservas pendientes.
- Sentencias pendientes de cobertura: dos, en el rango de líneas 58–60 de cancelacion_service.py.

La ejecución remota de GitHub Actions queda pendiente de validación mediante el Pull Request.

## 9. Integración continua

El workflow de GitHub Actions está configurado para:

1. Iniciar PostgreSQL 16.
2. Verificar su disponibilidad.
3. Instalar las dependencias mediante requirements-dev.txt.
4. Aplicar las migraciones.
5. Validar todo el backend con Ruff.
6. Ejecutar las pruebas unitarias.
7. Ejecutar las pruebas de integración.
8. Comprobar la cobertura conjunta e individual.

Se conservan las verificaciones existentes del frontend.

La ejecución remota del workflow queda pendiente de verificación mediante el Pull Request.

## 10. Seguridad y aislamiento

- Las pruebas no deben utilizar Neon.
- No se modifican las credenciales del archivo .env.
- La fixture de conexión valida el servidor, usuario y nombre de la base de pruebas.
- Los escenarios transaccionales revierten sus modificaciones mediante rollback.
- Si TEST_DATABASE_URL no está configurada, las pruebas de integración se omiten localmente y fallan en CI.
- Las pruebas auxiliares entre conexiones utilizan tablas independientes que se eliminan al finalizar.

## 11. Limitaciones

- El 100 % de cobertura de sentencias no garantiza la ausencia de errores ni la cobertura de todos los escenarios posibles.
- Las pruebas entre conexiones verifican visibilidad transaccional y rollback, pero no simulan todavía una competencia real por la misma silla.
- Las fixtures transaccionales existentes no proporcionan automáticamente limpieza de datos de dominio confirmados mediante commit.
- Los resultados de GitHub Actions deben verificarse en el Pull Request.
- No se han modificado las reglas de negocio de producción.

## 12. Finalización de la sesión local

Al terminar las pruebas, cerrar la terminal dedicada o eliminar las variables temporales:

```powershell
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
```

Detener el contenedor cuando no se necesite:

```powershell
docker stop viajaya-db-test
```

## Validación de regresión B9

La regresión local posterior a la actualización documental
confirmó 689 pruebas backend aprobadas, incluyendo las
66 pruebas de integración.

Coberturas:

- Compra: 96%.
- Cancelación: 93,33%.
- Combinada: 94,29%.

Se verificó Alembic hasta 0009_imagenes_cloudinary
exclusivamente en PostgreSQL local de pruebas.

Los resultados de las secciones anteriores se conservan
como evidencia histórica de sus respectivas entregas.

Consultar el [informe técnico B9](../docs/b9-documentation-docstrings.md).
