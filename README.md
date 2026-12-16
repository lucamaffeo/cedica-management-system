# 🐎 Sistema de Gestión – CEDICA

Aplicación web desarrollada en equipo para la gestión integral de CEDICA (Centro de Equitación para Discapacitados con Caballos Asistentes), una organización sin fines de lucro dedicada a terapias asistidas con caballos.

El proyecto tiene dos partes:

- **Admin** (`admin/`): panel de administración interno hecho con Flask, con vistas renderizadas en el servidor y una pequeña API pública.
- **Portal** (`portal/`): sitio público hecho con Vue 3, que muestra las noticias y tiene un formulario de contacto.

## ⚙️ Funcionalidades

- Autenticación propia (email y contraseña con hash) y login opcional con Google.
- Control de acceso por roles y permisos: administración, técnica, ecuestre, voluntariado y editor.
- Gestión de usuarios, jinetes/amazonas, equipo, caballos, cobros y pagos.
- Documentos asociados a jinetes, empleados y caballos, guardados en MinIO o en cualquier almacenamiento compatible con S3.
- Reportes con filtros y gráficos estadísticos (matplotlib).
- Gestión de contenidos (noticias) y de los mensajes de contacto que llegan desde el portal.
- API pública: `GET /api/articles` (noticias publicadas) y `POST /api/messages` (formulario de contacto).

## 🚀 Tecnologías

| Parte | Stack |
|---|---|
| Admin | Python 3.12+, Flask 3, SQLAlchemy 2.0, PostgreSQL, Marshmallow, Flask-WTF (CSRF), Flask-Limiter, MinIO, Poetry |
| Portal | Vue 3, Vue Router, Pinia, Axios, Tailwind CSS, Vite, reCAPTCHA v2 |

## 📁 Estructura

```
cedica-management-system/
├── admin/                  # Backend Flask
│   ├── app.py              # Punto de entrada
│   ├── .env.example        # Variables de entorno disponibles
│   ├── src/core/           # Config, modelos, repositorios, validaciones, seeds
│   ├── src/web/            # Controladores, API, templates, helpers
│   └── public/static/      # CSS e imágenes (servidos en /static)
├── portal/                 # Frontend Vue
│   ├── .env.example
│   └── src/                # Vistas, componentes, stores, router
└── calculator/             # Utilidad de práctica (independiente del sistema)
```

## 💻 Correrlo en local

### Requisitos

- **Python 3.12 o superior** (probado con 3.14) y **[Poetry](https://python-poetry.org/)**
- **PostgreSQL** corriendo en `localhost:5432`
- **Node.js 18 o superior**

### 1. Base de datos

Creá la base `grupo10`:

```bash
psql -U postgres -c "CREATE DATABASE grupo10;"
```

Por defecto el admin se conecta con el usuario `postgres` y la contraseña `postgres`. Si los tuyos son distintos, mirá el paso 2.

### 2. Admin (backend)

```bash
cd admin
poetry install

# Solo si tus datos de Postgres no son los de por defecto:
cp .env.example .env      # y editá DATABASE_USERNAME / DATABASE_PASSWORD

# Crear las tablas y cargar los datos de prueba (la primera vez)
poetry run flask --app app.py reset-db
poetry run flask --app app.py seeds-db

# Levantar el servidor
poetry run flask --app app.py run
```

El panel queda en **http://localhost:5000**.

> ⚠️ `reset-db` **borra todas las tablas** y las vuelve a crear. Usalo solo para inicializar o resetear la base.

### 3. Portal (frontend)

En otra terminal:

```bash
cd portal
npm install
cp .env.example .env      # apunta a http://localhost:5000
npm run dev
```

El portal queda en **http://localhost:5173**.

En desarrollo, el formulario de contacto usa las [claves de prueba de reCAPTCHA de Google](https://developers.google.com/recaptcha/docs/faq): el captcha siempre valida y muestra un aviso de "solo para pruebas".

### Usuarios de prueba

Los crea `seeds-db` y **son solo para desarrollo**:

| Rol | Email | Contraseña |
|---|---|---|
| System Admin | admin@admin.com | admin |
| Administración | rol2@mail.com | 123456 |
| Técnica | rol3@mail.com | 123456 |
| Voluntariado | rol4@mail.com | 123456 |
| Ecuestre | rol5@mail.com | 123456 |
| Editor | rol6@mail.com | 123456 |

### Qué funciona sin configurar nada extra

- ✅ Todo el panel: usuarios, jinetes, caballos, cobros, reportes, contenidos y contactos.
- ✅ El portal: noticias y formulario de contacto.
- ❌ La subida y descarga de archivos necesita un MinIO o un almacenamiento S3 (`MINIO_*` en `.env`). Los documentos de tipo *enlace* sí funcionan.
- ❌ El login con Google necesita `client_secrets.json`. Si no está, el botón no se muestra.

## 🔒 Seguridad

- **CSRF**: todos los formularios del panel llevan token (Flask-WTF), y las acciones de borrado y el cierre de sesión son `POST`, nunca links `GET`.
- **Cabeceras HTTP**: `X-Frame-Options: DENY` (evita clickjacking), `X-Content-Type-Options: nosniff` y `Referrer-Policy`.
- **Control de acceso**: cada ruta verifica el permiso correspondiente. Los documentos exigen el permiso de la entidad a la que pertenecen (por ejemplo `horse_show` o `rider_update`) y se valida que el documento sea de esa entidad.
- **Rate limiting**: el login permite 5 intentos por minuto por IP, y el formulario de contacto 5 mensajes por minuto.
- **reCAPTCHA** validado en el backend antes de guardar un mensaje de contacto.
- **CORS** restringido: solo los orígenes de `CORS_ORIGINS` pueden llamar a `/api/*`.
- **Sesión**: cookie `HttpOnly` y `SameSite=Lax`, `Secure` en producción. La sesión se regenera al iniciar sesión.
- **Contraseñas** con hash (Werkzeug). Las consultas pasan por el ORM, sin SQL armado a mano. Jinja escapa el HTML automáticamente.
- En **producción** la app no arranca sin `SECRET_KEY` ni `DATABASE_URL`.

## ▲ Demo en Vercel

La demo pública corre con `FLASK_ENV=demo`. En ese modo el admin usa **SQLite** en el directorio temporal, crea las tablas y carga los datos de prueba al arrancar, y los **reinicia solos** cada `DEMO_RESET_HOURS` horas (6 por defecto). No necesita una base externa.

Son dos proyectos de Vercel creados desde el mismo repo, con **Production Branch = `development`** (*Settings → Git*):

| Proyecto | Root Directory | Variables de entorno |
|---|---|---|
| Admin | `admin` | `FLASK_ENV=demo`, `SECRET_KEY=<valor aleatorio>`, `CORS_ORIGINS=https://<url-del-portal>` |
| Portal | `portal` | `VITE_API_BASE_URL=https://<url-del-admin>` |

Limitaciones de la demo:

- Cada instancia de Vercel tiene su propia copia de la base, así que un cambio puede no verse si el siguiente pedido lo atiende otra instancia. Al reiniciarse una instancia, los datos vuelven al estado inicial.
- Sin MinIO no se pueden subir archivos, pero los documentos de tipo enlace funcionan.
- El formulario de contacto usa la clave de prueba de reCAPTCHA salvo que se configuren `RECAPTCHA_SECRET_KEY` y `VITE_RECAPTCHA_SITE_KEY`.

## 🌐 Producción

Hay que definir `FLASK_ENV=production` y al menos `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS` (la URL del portal) y `RECAPTCHA_SECRET_KEY`. En el portal, `VITE_API_BASE_URL` y `VITE_RECAPTCHA_SITE_KEY`. Todas las variables están documentadas en [admin/.env.example](admin/.env.example) y [portal/.env.example](portal/.env.example).

## 🧹 Lint del portal

```bash
cd portal
npm run lint
npm run format
```

## 👥 Equipo

Proyecto desarrollado en equipo como trabajo académico.
