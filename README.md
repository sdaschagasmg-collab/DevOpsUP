# DevOpsUP — ProductsApi

API REST de gestión de productos desarrollada como Trabajo Práctico Integrador de la materia DevOps. Cubre el ciclo de vida completo: desarrollo, tests, versionado, empaquetado con Docker, CI/CD con GitHub Actions y observabilidad con OpenTelemetry y Grafana Cloud.

## Tabla de contenidos

1. [Requisitos previos](#requisitos-previos)
2. [Estructura del proyecto](#estructura-del-proyecto)
3. [Cómo ejecutar la API](#cómo-ejecutar-la-api)
4. [Endpoints disponibles](#endpoints-disponibles)
5. [Cómo correr los tests](#cómo-correr-los-tests)
6. [Docker y Docker Compose](#docker-y-docker-compose)
7. [Flujo de trabajo (branching)](#flujo-de-trabajo-branching)
8. [Convención de commits](#convención-de-commits)
9. [Integración continua](#integración-continua)
10. [Estrategia de versionado](#estrategia-de-versionado)
11. [Publicación Docker](#publicación-docker)
12. [Observabilidad y monitoreo](#observabilidad-y-monitoreo)
13. [Informe técnico](#informe-técnico)

---

## Requisitos previos

- [.NET SDK 10.0](https://dotnet.microsoft.com/download) o superior (`dotnet --version` debe reportar `10.0.400` o compatible).
- Git.
- Docker y Docker Compose (para ejecutar en contenedor).
- Visual Studio 2026 o VS Code con la extensión de C#.

## Estructura del proyecto

```text
DevOpsUP/
├── .github/workflows/
│   ├── ci.yml                             # CI: lint, tests y build en cada PR
│   ├── release.yml                        # Calcula y crea el próximo tag desde main
│   └── docker-publish.yml                 # Publica la imagen y llama al deploy hook de Render
├── docs/evidencias/                       # Capturas usadas en el informe
├── grafana/dashboards/
│   └── products-api-golden-signals.json   # Dashboard personalizado (Golden Signals)
├── src/
│   └── ProductsApi/                       # Proyecto principal (API)
│       ├── Controllers/
│       │   └── ProductsController.cs      # Endpoints CRUD de productos
│       ├── Middleware/
│       │   └── JsonRequestLoggingMiddleware.cs  # Logs JSON por request
│       ├── Models/
│       │   └── Product.cs                 # Modelo de dominio
│       ├── Services/
│       │   ├── IProductService.cs         # Contrato del servicio
│       │   └── InMemoryProductService.cs  # Implementación en memoria
│       ├── Program.cs                     # Configuración y arranque de la app
│       └── appsettings.json
├── tests/
│   └── ProductsApi.Tests/                 # Tests unitarios (xUnit + Moq)
│       └── ProductsControllerTests.cs
├── .dockerignore
├── .env.example                           # Variables de entorno de ejemplo (OTLP)
├── Dockerfile                             # Multi-stage, non-root
├── docker-compose.yml                     # Entorno local reproducible
├── DevOpsUP.slnx                          # Archivo de solución
└── README.md
```

## Cómo ejecutar la API

Desde la raíz del repositorio:

```bash
dotnet run --project src/ProductsApi
```

La API queda disponible en la URL indicada en consola (por defecto sería algo como `https://localhost:xxxx`). También se puede explorar y probar todos los endpoints desde Swagger UI, disponible en:

```text
https://localhost:xxxx/swagger
```

La documentación interactiva (Swagger / OpenAPI) también queda expuesta en el contenedor (entorno `Production`): `http://localhost:8080/swagger`.

![Swagger UI](docs/evidencias/swagger.png)

## Endpoints disponibles

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/products` | Lista todos los productos |
| GET | `/api/products/{id}` | Obtiene un producto por ID |
| POST | `/api/products` | Crea un nuevo producto |
| PUT | `/api/products/{id}` | Actualiza un producto existente |
| DELETE | `/api/products/{id}` | Elimina un producto |

## Cómo correr los tests

Desde la raíz del repositorio:

```bash
dotnet test tests/ProductsApi.Tests
```

El proyecto de tests utiliza xUnit como framework de testing y Moq para simular dependencias (`IProductService`), cubriendo los principales casos de uso del `ProductsController`.

## Docker y Docker Compose

### Dockerfile

| Práctica | Implementación |
|----------|----------------|
| Multi-stage build | Etapa `build` con `dotnet/sdk:10.0` y etapa final con `dotnet/aspnet:10.0-noble-chiseled` |
| Imagen base ligera y específica | Imagen *chiseled* (mínima, sin shell ni gestor de paquetes). No se usa el tag `latest` |
| Usuario non-root | `USER app` en la imagen final |
| Optimización de caché | Primero se copian solo los `.csproj` y se ejecuta `dotnet restore`; recién después se copia el código fuente. Si solo cambia el código, la capa de dependencias se reutiliza |

### Docker Compose

Levantar el entorno completo con un solo comando:

```bash
cp .env.example .env      # completar con los datos OTLP de Grafana Cloud
docker compose up --build
```

La API queda disponible en `http://localhost:8080` (Swagger en `http://localhost:8080/swagger`).

| Variable | Descripción |
|----------|-------------|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Endpoint OTLP de Grafana Cloud |
| `OTEL_EXPORTER_OTLP_HEADERS` | Cabeceras de autenticación OTLP |

> Los valores reales viven en `.env`, que no se versiona.

## Flujo de trabajo (branching)

Este proyecto sigue un modelo simplificado de GitHub Flow:

- `main`: rama protegida, siempre estable y desplegable. No se permite push directo.
- `feature/*`, `fix/*`, `docs/*`: ramas de trabajo de corta duración, integradas a `main` exclusivamente mediante **Pull Requests**.

La protección se aplica con un **ruleset** sobre `main`:

- Pull Request obligatorio antes de mergear.
- Checks de estado requeridos: `Lint`, `Unit Tests` y `Build`.
- Force push y borrado de la rama bloqueados.

![Ruleset de main con checks requeridos](docs/evidencias/branch-required-checks.png)

## Convención de commits

El historial de commits sigue la especificación de Conventional Commits:

| Prefijo | Uso |
|---------|-----|
| `feat:` | Nueva funcionalidad |
| `fix:` | Corrección de errores |
| `docs:` | Cambios en documentación |
| `test:` | Agregado o modificación de tests |
| `refactor:` | Cambios de código que no alteran el comportamiento |
| `chore:` | Tareas de mantenimiento (configuración, dependencias, etc.) |
| `ci:` | Cambios en la configuración de integración continua |

## Integración continua

El workflow `.github/workflows/ci.yml` se ejecuta en cada Pull Request hacia `main` y está dividido en jobs modulares:

| Job | Qué hace |
|-----|----------|
| `Lint` | `dotnet format --verify-no-changes` (verifica el formato del código) |
| `Unit Tests` | `dotnet test` en modo Release |
| `Build` | `dotnet build` en Release. Depende de `Lint` y `Unit Tests` (`needs`) |

El job `Unit Tests` también prueba el cálculo de versiones con `python3 -m unittest discover -s tests/versioning -v`.

Un Pull Request solo puede mergearse si estos jobs finalizan exitosamente (Andon Cord).

![Pipeline de CI con los tres checks en verde](docs/evidencias/ci-pr-checks-green.png)

## Estrategia de versionado

El proyecto utiliza Semantic Versioning (SemVer) para el etiquetado de releases, con el formato MAJOR.MINOR.PATCH (ej: v1.0.0):

- MAJOR: cambios incompatibles en la API.
- MINOR: nuevas funcionalidades compatibles con versiones anteriores.
- PATCH: correcciones de errores compatibles con versiones anteriores.

Al integrar un PR en `main`, `.github/workflows/release.yml` busca el mayor tag SemVer estable alcanzable y analiza todos los commits posteriores:

| Cambio | Incremento desde `v1.1.0` |
|--------|----------------------------|
| `fix:` o `fix(api):` | `v1.1.1` |
| `feat:` o `feat(api):` | `v1.2.0` |
| `feat!:` o un footer `BREAKING CHANGE:` | `v2.0.0` |
| Solo `docs:`, `test:`, `ci:`, `chore:` u otros tipos sin ruptura | No publica una versión |

Si hay varios cambios, prevalece el incremento mayor. Se ignoran tags de pre-release y de ramas no alcanzables desde el commit. Es necesario tener un tag estable inicial; si no existe, el workflow falla en lugar de inventar una versión. El merge mediante squash debe conservar un título Conventional Commit representativo del cambio; con merge commits se analizan también los commits integrados. Los cambios que no sean `feat` ni `fix` pueden marcar una ruptura con `!` o el footer `BREAKING CHANGE:`.

El workflow crea el tag en el commit integrado y **llama directamente** al workflow reutilizable de publicación. Esto es importante porque los eventos generados por `GITHUB_TOKEN` normalmente no disparan otros workflows. No se crea automáticamente un objeto GitHub Release: el tag es la referencia de la versión y se puede crear un Release manualmente si se necesita.

El job de versionado solicita `contents: write` para crear el tag y el de publicación solo `contents: read`. La configuración de Actions y las reglas de protección de tags deben permitir al token de Actions crear tags `v*`; la rama `main` sigue protegida y no recibe pushes directos. Los despliegues automáticos se serializan. Si falla la publicación o el hook después de crear el tag, se puede reejecutar el workflow fallido **antes de desplegar una versión posterior**: reutilizará el tag existente en ese commit. Un hook aceptado solo confirma que Render recibió la solicitud, no que el despliegue haya terminado correctamente.

La última versión publicada es **[`v1.1.0`](https://github.com/sdaschagasmg-collab/DevOpsUP/releases/tag/v1.1.0)**.

Evidencia histórica de la release `v1.0.3`:

![Release v1.0.3 en GitHub](docs/evidencias/release-v1.0.3.png)

## Publicación Docker

El proyecto cuenta con un workflow de GitHub Actions que construye y publica automáticamente la imagen Docker en Docker Hub.

### Publicación automática

El workflow `.github/workflows/docker-publish.yml` es llamado por el flujo automático y también admite un push manual de un tag estable SemVer, por ejemplo:

```text
v1.1.0
```

El workflow realiza las siguientes tareas:

- Inicia sesión en Docker Hub.
- Construye la imagen utilizando el `Dockerfile`.
- Publica la imagen en Docker Hub con el mismo tag de la versión.
- Dispara el **Deploy Hook de Render** pasando `imgURL` con la imagen recién publicada.

### Imagen Docker

La imagen publicada está disponible en:

```text
sdcsoftsolutions/devopsup:v1.1.0
```

Para descargarla:

```bash
docker pull sdcsoftsolutions/devopsup:v1.1.0
```

Para ejecutar la imagen:

```bash
docker run -p 8080:8080 sdcsoftsolutions/devopsup:v1.1.0
```

Luego, la API estará disponible en:

```text
http://localhost:8080
```

Evidencia histórica de la publicación del tag `v1.0.3` en Docker Hub:

![Tag v1.0.3 publicado en Docker Hub](docs/evidencias/dockerhub-tag-v1.0.3.png)

### Secretos de GitHub Actions

La publicación en Docker Hub y el despliegue en Render utilizan los siguientes secretos configurados en GitHub:

- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`
- `RENDER_DEPLOY_HOOK_URL`

### Despliegue continuo (CD)

El despliegue continuo automático está **implementado** mediante Deploy Hook de Render.
La versión desplegada en Render es `v1.1.0`.

Flujo:

1. Al integrar el PR, GitHub Actions calcula y crea el tag SemVer `vX.Y.Z`.
2. El mismo flujo invoca la publicación, que construye y publica la imagen `sdcsoftsolutions/devopsup:vX.Y.Z` desde ese commit.
3. El workflow llama al Deploy Hook de Render con `imgURL=docker.io/sdcsoftsolutions/devopsup:vX.Y.Z`.
4. Se comprueba en Render que el despliegue terminó correctamente con esa imagen y que el servicio está disponible en:

```text
https://devopsup-api.onrender.com/swagger/index.html
```

Evidencias históricas del despliegue y de Swagger en Render (la captura del deploy corresponde a `v1.0.3`):

![Deploy exitoso en Render vía Deploy Hook (v1.0.3)](docs/evidencias/deploy-hook-render-v1.0.3.png)
![Swagger en Render](docs/evidencias/swagger-render.png)

## Observabilidad y monitoreo

### Logs estructurados (JSON)

El middleware `JsonRequestLoggingMiddleware` emite un evento JSON por request con `timestamp`, `level`, `method`, `path`, `status_code`, `duration_ms` y `message`. El nivel depende del status: 2xx/3xx `Information`, 4xx `Warning` y 5xx `Error`. Los logs de la aplicación (`ILogger`) también se formatean en JSON.

```json
{"timestamp":"2026-10-19T19:30:00.1230000Z","level":"Information","method":"GET","path":"/api/products","status_code":200,"duration_ms":3.4,"message":"HTTP request completed"}
```

### Telemetría con OpenTelemetry y Grafana Cloud

La aplicación se instrumenta con OpenTelemetry (ASP.NET Core y Runtime) y exporta trazas y métricas por OTLP hacia Grafana Cloud. El endpoint y las credenciales se inyectan por variables de entorno (`OTEL_EXPORTER_OTLP_*`), sin secretos en el código.

### Dashboard personalizado (Golden Signals)

El dashboard fue construido desde cero, sin plantillas, y su definición está versionada en `grafana/dashboards/products-api-golden-signals.json`.

| Señal | Panel |
|-------|-------|
| Tráfico | Requests por segundo / RPM |
| Latencia | Percentiles p50 y p95 |
| Errores | Conteo de respuestas HTTP 4xx y 5xx |

![Dashboard de Golden Signals en Grafana](docs/evidencias/grafana.png)

## Informe técnico

### 1. Arquitectura del pipeline

```mermaid
flowchart LR
    DEV[Developer] -->|git push rama| PR[Pull Request a main]
    PR --> CI

    subgraph CI [GitHub Actions - CI]
        LINT[Lint<br/>dotnet format] --> BUILD
        TEST[Unit Tests<br/>dotnet test] --> BUILD[Build<br/>dotnet build]
    end

    CI -->|checks en verde| MERGE[Merge a main]
    CI -.->|falla: Andon Cord| STOP[Merge bloqueado]
    MERGE --> TAG[Versionado automático<br/>tag SemVer vX.Y.Z]
    TAG -->|llamada directa| PUB[GitHub Actions<br/>docker build + push]
    PUB --> HUB[(Docker Hub<br/>devopsup:vX.Y.Z)]
    HUB --> RENDER[Render<br/>Deploy Hook + imgURL]

    APP[API en ejecución en Render] -.->|OTLP| GRAF[Grafana Cloud<br/>Dashboard Golden Signals]
```

| Componente | Herramienta |
|------------|-------------|
| Control de versiones y PRs | GitHub |
| Linter | `dotnet format` |
| Runner de CI | GitHub Actions (`ubuntu-latest`) |
| Tests | xUnit + Moq |
| Versionado y releases | Conventional Commits + tags SemVer |
| Registro de imágenes | Docker Hub |
| Hosting/CD | Render (Deploy Hook) |
| Observabilidad | OpenTelemetry + Grafana Cloud |

### 2. Justificación técnica y decisiones de diseño

**Optimización de contenedores**

- **Imagen base:** `aspnet:10.0-noble-chiseled`, mínima y sin shell ni gestor de paquetes. Reduce tamaño y superficie de ataque. Se fija una versión específica, nunca `latest`.
- **Multi-stage:** el SDK, que es pesado, solo se usa para compilar. La imagen final contiene únicamente el runtime y los binarios publicados.
- **Capas y caché:** se copian primero los `.csproj` y se restauran las dependencias. Esa capa solo se invalida si cambian las dependencias, no con cada cambio de código.
- **Seguridad:** la aplicación corre con el usuario no privilegiado `app`.

**Estrategia de integración**

- **GitHub Flow (trunk-based simplificado):** `main` siempre estable, ramas cortas y PRs obligatorios.
- **Protección de ramas:** ruleset activo sobre `main` con PR obligatorio y checks `Lint`, `Unit Tests` y `Build` requeridos.
- **Versionado:** Conventional Commits determinan el próximo tag SemVer `vX.Y.Z`; el flujo invoca directamente la publicación de esa imagen y el hook de Render.

### 3. Aplicación de la filosofía DevOps

**Primera Forma: flujo y consistencia**

- *Tareas 100% automatizadas:* verificación de formato, ejecución de tests, compilación, build de la imagen Docker, publicación en Docker Hub con el tag de versión y deploy automático en Render por Deploy Hook.
- *Entorno idéntico:* el mismo `Dockerfile`, con versiones fijas de imagen base, se usa en local (`docker compose`) y en el pipeline de publicación. Lo que se prueba es lo que se publica y despliega.

**Segunda Forma: feedback rápido y Andon Cord**

- *Dónde corta el pipeline:*
  1. `Lint`: si el código no cumple el formato, falla.
  2. `Unit Tests`: si una prueba falla, falla.
  3. `Build`: no corre si alguno de los anteriores falló (`needs`).

  Con los tres checks requeridos en el ruleset de `main`, el PR no puede mergearse.
- *Visibilidad de fallos en ejecución:* los errores HTTP 5xx y la latencia alta se detectan en el dashboard de Grafana Cloud mediante métricas de OpenTelemetry (conteo de 4xx/5xx y percentiles p50/p95). Se pueden correlacionar con los logs JSON (`status_code`, `path`, `duration_ms`).

**Tercera Forma: aprendizaje y simulación de fallos**

*Experimento 1: test unitario roto a propósito (CI).*

- **Escenario:** en la rama `fix/demo-test-fallido` se cambió el assert de `GetAll_ReturnsOkWithProductList` (de `2` a `99`) y se abrió un PR.
- **Reacción del sistema:** el job `Unit Tests` falló, `Build` no se ejecutó y GitHub bloqueó el merge por los checks requeridos del ruleset.
- **Corrección:** se restauró el test con el commit `fix: restaurar test`, los tres checks pasaron a verde y recién entonces se mergeó.
- **Aprendizaje:** el defecto quedó detenido en el PR, antes de llegar a `main` o a un artefacto publicado.

![Merge bloqueado por Unit Tests fallido](docs/evidencias/andon-cord.png)

![Checks en verde tras la corrección](docs/evidencias/ci-pr-checks-green.png)

*Experimento 2: errores HTTP 4xx (monitoreo).*

- **Escenario:** se generó tráfico contra la API en ejecución, incluyendo muchas solicitudes a un recurso inexistente (`/api/products/999999`).
- **Reacción del sistema:** el panel de errores del dashboard de Grafana reflejó el aumento de respuestas 4xx, y los logs JSON registraron esas solicitudes con `level: Warning` y `status_code: 404`.

![Panel de errores en Grafana](docs/evidencias/grafana.png)

### 4. Principios Lean (reducción de desperdicio)

| Desperdicio (muda) | Cómo lo evita la solución |
|--------------------|---------------------------|
| Esperas y tareas manuales de compilación, prueba y empaquetado | CI y publicación automatizadas con GitHub Actions |
| Bugs detectados tarde, en producción | Lint y tests en cada PR (Andon Cord) más monitoreo con Golden Signals |
| Configuración manual y entornos inconsistentes ("en mi máquina funciona") | Dockerfile versionado, Docker Compose reproducible y despliegue automatizado por tag en Render |