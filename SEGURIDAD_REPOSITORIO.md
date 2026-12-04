
# A6 — Protección y seguridad del repositorio

## 1. Objetivo

Proteger las ramas principales de ViajaYa, automatizar
la actualización de dependencias y detectar posibles
credenciales expuestas en el repositorio.

## 2. Archivos implementados

- .github/dependabot.yml
- .github/workflows/security.yml
- .gitignore
- SEGURIDAD_REPOSITORIO.md

## 3. Dependabot

Se configuraron cinco revisiones de dependencias:

- Python: /backend.
- npm: /frontend.
- Docker: /backend.
- Docker: /frontend.
- GitHub Actions: /.

Las actualizaciones de versiones se programaron
semanalmente, los lunes, con develop como rama destino.

El archivo debe incorporarse a la rama predeterminada
main para activar el servicio.

Las actualizaciones de seguridad de Dependabot siguen
las reglas de la rama predeterminada.

La cobertura de Dockerfile.prod y de los manifiestos
secundarios debe comprobarse en GitHub.

## 4. Detección automatizada de secretos

Se implementó un workflow independiente denominado
Security, que utiliza Gitleaks v8.30.1.

La imagen Docker está fijada mediante un digest SHA-256
para garantizar la reproducibilidad del análisis.

El workflow se ejecuta en:

- Pull Requests hacia develop y main.
- Push a develop y main.
- Ejecución manual.

Características:

- Historial completo de la rama analizada.
- Permisos de lectura.
- Credenciales de checkout no persistentes.
- Análisis sin conexión de red.
- Montaje del repositorio en modo solo lectura.
- Redacción de secretos detectados.
- Código de salida 1 ante hallazgos.
- Tiempo máximo de ejecución de 10 minutos.

## 5. Protección de archivos sensibles

Se agregaron exclusiones a .gitignore para:

- Archivos PEM.
- Claves privadas KEY.
- Certificados P12 y PFX.
- credentials.json.
- secrets.json.
- Informes locales de Gitleaks.

Se conservaron las exclusiones de archivos .env
y la disponibilidad de .env.example.

## 6. Resultados de las validaciones

Fecha: 4 de diciembre de 2026.

Commit base: f2415d8.

Herramienta: Gitleaks v8.30.1.

Análisis inicial:

- 106 commits analizados.
- 0 secretos detectados.
- Código de salida 0.

Análisis ampliado:

- 107 commits analizados.
- 1.71 MB de información examinada.
- Tiempo: 5.84 segundos.
- 0 secretos detectados.
- Código de salida 0.

Pruebas de comportamiento:

- Token ficticio: 1 hallazgo, código 1 esperado.
- Archivo limpio: 0 hallazgos, código 0 esperado.

La primera prueba con una clave privada ficticia
no coincidió con los patrones del detector.
Se sustituyó por un token sintético reconocible.

Validaciones adicionales:

- Actionlint: código 0.
- Dependabot: estructura YAML válida.
- Cinco configuraciones de actualización.
- Exclusiones de Git verificadas.

Las pruebas se realizaron sin utilizar credenciales
reales y sin modificar servicios de producción.

## 7. Protección de ramas propuesta

Aplicar reglas independientes a main y develop:

- Requerir Pull Request antes de fusionar.
- Exigir mínimo una aprobación.
- Invalidar aprobaciones obsoletas.
- Resolver conversaciones pendientes.
- Exigir comprobaciones automatizadas.
- Exigir actualización respecto a la rama base.
- Bloquear force push.
- Bloquear eliminación de ramas.
- Restringir excepciones a las reglas.

Comprobaciones propuestas:

- Backend · tests
- Backend · alembic check
- Frontend · lint and build
- Security - secret scanning

Los nombres deben verificarse en GitHub antes
de establecerlos como obligatorios.

## 8. Configuraciones administrativas pendientes

El colaborador responsable de A6 no dispone de
permisos administrativos sobre el repositorio.

La propietaria debe configurar:

- Protección de main y develop.
- Revisiones obligatorias.
- Comprobaciones obligatorias.
- Dependabot alerts.
- Dependabot security updates.
- Secret scanning, si está disponible.
- Push protection, si está disponible.

La disponibilidad de estas funciones depende
del plan y la visibilidad del repositorio.

Las comprobaciones obligatorias deben activarse
después de comprobar que los workflows funcionan.

## 9. Limitaciones

Gitleaks no garantiza la ausencia absoluta
de credenciales en el proyecto.

El análisis ampliado comprende las referencias
Git disponibles localmente.

No se modificó el historial de Git.

Los resultados locales no certifican todavía
la ejecución del workflow en GitHub Actions.

Dependabot requiere validación en GitHub.

No se han aplicado las reglas administrativas
debido a la falta de permisos.

A6 requiere confirmación de estas configuraciones
antes de considerarse completamente finalizada.
