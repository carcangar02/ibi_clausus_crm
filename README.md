# 🎵 IBI Clausus CRM

Sistema de gestión integral para la dirección de una banda de música (asociación cultural sin ánimo de lucro), desarrollado en **Django**. Centraliza la planificación de actuaciones, control de asistencias y convocatorias, liquidación de dietas y kilometrajes, archivo documental en PDF y balances económicos.

---

## 🏗️ Arquitectura y Módulos

```text
ibi_clausus_crm/
├── core/           # Configuración Django (settings, urls, wsgi/asgi)
├── eventos/        # Actuaciones, convocatorias, asistencia y transportes
├── personal/       # Músicos, instrumentos, roles y evaluaciones
├── clientes/       # Entidades contratantes (Ayuntamientos, Cofradías, Comisiones)
├── tesoreria/      # Cobros, liquidación de dietas/km, gastos y balances
├── documentos/     # Generación de PDFs (ReportLab / WeasyPrint) y adjuntos
├── templates/      # Vistas HTML del panel de dirección
├── Dockerfile
└── docker-compose.yml
```

### Funcionalidades Clave
* **Seguridad y Control de Acceso**: Middleware global (`StaffLoginRequiredMiddleware`) que restringe todas las rutas y archivos `/media/` exclusivamente a usuarios autenticados con permisos de dirección (`is_staff`), con protección CSRF y cookies de sesión `HttpOnly`.
* **Gestión de Convocatorias**: Altas/bajas ágiles de músicos y validación de asistencia real tras cada actuación.
* **Dietas y Kilometraje**: Cálculo diferenciado por rol/sección y abono de kilometraje editable para vehículos particulares.
* **Archivo Documental y PDFs**: Generación de **Convocatoria Final** y **Memoria de Tesorería**, además de custodia de contratos, justificantes y facturas.
* **Despliegue Contenerizado**: Preparado con `Dockerfile` y `docker-compose.yml` para producción con PostgreSQL y Gunicorn/Waitress.

---

## 🛠️ Stack Tecnológico
* **Backend**: Python, Django 5.x
* **Base de datos**: SQLite (desarrollo) / PostgreSQL (`psycopg2-binary`)
* **Documentos**: ReportLab, WeasyPrint (Linux), Pillow
* **Infraestructura**: Docker, Docker Compose, Gunicorn / Waitress

---

## 🚀 Puesta en Marcha

```bash
# 1. Crear y activar entorno virtual
python -m venv venv
# Windows: venv\Scripts\activate | Linux/Mac: source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env

# 4. Migrar base de datos y arrancar
python manage.py migrate
python manage.py runserver
```

O con Docker:
```bash
docker compose up --build
```

### Tests
```bash
python manage.py test
```
