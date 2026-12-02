# Turnix Admin

<p align="center">
  <a href="https://github.com/strigonix/turnix-admin/tags"><img src="https://img.shields.io/github/v/tag/strigonix/turnix-admin?sort=date&amp;label=version&amp;logo=github" alt="Versión"></a>
  <a href="https://github.com/strigonix/turnix-admin/actions/workflows/ci.yaml"><img src="https://github.com/strigonix/turnix-admin/actions/workflows/ci.yaml/badge.svg?event=pull_request" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-176349" alt="Licencia: CC BY-NC-SA 4.0"></a>
  <a href="https://github.com/orgs/strigonix/packages/container/package/turnix-admin"><img src="https://img.shields.io/badge/Docker-GHCR-2496ED?logo=docker&amp;logoColor=white" alt="Docker: ghcr.io/strigonix/turnix-admin"></a>
  <a href="https://turnix.codigojose.com"><img src="https://img.shields.io/badge/website-Turnix-176349" alt="Web de Turnix"></a>
</p>

[Read in English](README.md)

Turnix Admin es la consola local para gestionar los tokens de Turnix y consultar
los fallos de la ingesta del BOE. FastAPI sirve la API privada y el frontal
Svelte compilado desde el mismo origen. La interfaz utiliza componentes del
[Flowbite Svelte Admin Dashboard](https://github.com/themesberg/flowbite-svelte-admin-dashboard).

## Ejecutar en local

Instala Python 3.15.2, [uv](https://docs.astral.sh/uv/), Node.js 24 y npm. Usa
un esquema de MariaDB de Turnix con la revisión `0007_production` o
posterior. En una instalación nativa, aplica el esquema desde el
directorio de Turnix con `uv run --locked turnix --env-file .env.migrate migrate`
antes de iniciar la consola. Con Compose, la migración es automática.

Desde este directorio, prepara la configuración y compila el frontal:

```sh
cp .env.example .env
chmod 600 .env
(cd frontend && npm ci && npm run build)
cd backend
uv sync --locked --python 3.15
uv run --locked turnix-admin --env-file ../.env --static-dir ../frontend/dist
```

Completa `.env` antes de iniciar el servidor. Define
`TURNIX_ADMIN_USERNAME` y `TURNIX_ADMIN_PASSWORD` para el inicio de sesión.
Configura también las variables `TURNIX_ADMIN_DB_HOST`,
`TURNIX_ADMIN_DB_PORT`, `TURNIX_ADMIN_DB_NAME`, `TURNIX_ADMIN_DB_USER` y
`TURNIX_ADMIN_DB_PASSWORD`. Consulta los
[permisos de MariaDB](#permisos-de-mariadb) para la cuenta dedicada.
También puedes leer las contraseñas de archivos montados con
`TURNIX_ADMIN_PASSWORD_FILE` y `TURNIX_ADMIN_DB_PASSWORD_FILE`.
Las rutas internas `/health/live` y `/health/ready` comprueban el proceso
y la compatibilidad con el esquema, respectivamente.

Abre [Turnix Admin en localhost](http://127.0.0.1:8010/). En **Tokens de API**
puedes emitir o revocar tokens. Copia el secreto antes de cerrar su diálogo.
**Fallos del BOE** permite filtrar por fechas, fase, identificador y texto,
marcar fallos como resueltos con una nota opcional y recuperar el historial
mediante el filtro de estado.

## Permisos de MariaDB

Crea una cuenta dedicada después de que Turnix haya creado el esquema.
Limita el origen a la dirección o red desde la que se conecta Admin y
concede estos permisos con la cuenta propietaria. Ajusta el nombre del
esquema, del usuario y del host para que coincidan con tu configuración.

```sql
GRANT SELECT (id, label, role, created_at_utc, revoked_at_utc, latest_request_utc),
      INSERT (label, role, created_at_utc, token_sha256),
      UPDATE (revoked_at_utc)
ON turnix.api_tokens TO 'turnix_admin'@'host_cliente';

GRANT SELECT, UPDATE (resolved_at_utc, resolution_note)
ON turnix.boe_update_failures TO 'turnix_admin'@'host_cliente';

GRANT SELECT ON turnix.turnix_schema TO 'turnix_admin'@'host_cliente';
GRANT SELECT ON turnix.turnix_operations TO 'turnix_admin'@'host_cliente';
```

Estos permisos permiten gestionar tokens, resolver fallos y consultar el
registro de operaciones sin poder modificar el esquema.

## Docker y despliegue

Compila localmente con `docker build -t turnix-admin:local .`. El despliegue
junto a Turnix y MariaDB se documenta en
[Turnix Compose](https://github.com/strigonix/turnix-compose/blob/main/README.es.md). La imagen
publicada es `ghcr.io/strigonix/turnix-admin:<versión>`. Compose carga
`.env.turnix-admin`, una copia rellenada de `.env.example`. Usa los valores
de contenedor descritos en la plantilla y un proxy HTTPS privado. El
`docker compose up` normal aplica las migraciones pendientes antes de
arrancar Admin.

Docker compila el frontal con Vite y copia el `dist` a `/app/frontend/dist`.
Vite minifica JavaScript y CSS y genera variantes Brotli y gzip. El servidor
las negocia con `Accept-Encoding`, permite guardar en caché los archivos con
hash y revalida el HTML al volver a la página.

## Desarrollo

Para editar el frontal con recarga en caliente, sirve solo la API omitiendo
`--static-dir` y ejecuta `npm run dev` en `frontend/`. Vite reenvía `/api/`
al puerto 8010. Usa `TURNIX_ADMIN_DEV_API` si el backend escucha en otro puerto.

En `backend/`, ejecuta `uv run --locked ruff check`,
`uv run --locked mypy src` y `uv run --locked pytest`. En `frontend/`, usa
`npm run lint`, `npm run check` y `npm test`. Para probar con MariaDB, apunta
`TURNIX_ADMIN_TEST_DB_URL` a un esquema desechable `turnix_admin_test`
preparado con las migraciones de Turnix y `backend/tests/seed.sql`.
### Pruebas E2E del frontal

Ejecuta este comando desde la raíz del repositorio con las dependencias del
frontal instaladas y los ejecutables de MariaDB y `uv` en el PATH.

```bash
npm --prefix frontend run test:e2e
```

El comando instala Chromium si hace falta, compila el frontal, inicia Admin
con una MariaDB nueva y credenciales temporales, y limpia el entorno al salir.
Pasa las opciones de Playwright tras `--`, por ejemplo
`npm --prefix frontend run test:e2e -- --headed --grep "resolves a failure"`.

Abre `frontend/playwright-report/index.html` para revisar la última ejecución.
GitHub Actions adjunta el informe como artefacto `playwright-report`. El
informe de la release publicada también se enlaza desde GitHub Pages.

### Documentación generada

La [referencia generada](https://strigonix.github.io/turnix-admin/) reúne la
documentación del backend y del frontal.

Con las dependencias de ambos instaladas, ejecuta
`python3 scripts/build_docs.py build/pages` desde la raíz del repositorio para
reproducir la estructura de GitHub Pages. En Windows, usa
`py -3.15 scripts/build_docs.py build/pages`. Abre `build/pages/index.html` para
elegir entre las dos referencias.


## Ramas y pull requests

- Abre las PR de `feature/**` contra `development` y fusiónalas con squash.
- Para publicar una versión, ejecuta **Prepare release promotion** en `main`.
  La App de GitHub fecha el changelog en UTC y abre una PR de
  `release/<versión>` contra `main`. Fusiónala con un commit de fusión. El
  workflow crea el tag y publica la imagen y la documentación. La App borra
  la rama de release fusionada.
- Abre las PR de `hotfix/**` críticos desde este repositorio contra `main` y
  fusiónalas con squash. Si hace falta, lleva el arreglo a `development`
  mediante una PR de `feature/**`.
- CI exige CodeQL y al menos el 80 % de cobertura de líneas por separado
  para backend y frontend. El propietario del código aprueba el último
  commit de las PR ajenas. Sus propias PR superan ese check automáticamente.
  Fusiona desde GitHub cuando pasen las comprobaciones obligatorias.

## Licencia

El material original se distribuye bajo [CC BY-NC-SA 4.0 Internacional](LICENSE).
Las dependencias de terceros mantienen sus propias licencias.
