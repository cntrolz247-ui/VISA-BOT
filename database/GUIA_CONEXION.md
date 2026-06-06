# Guía de conexión: MySQL Workbench ↔ Backend Node.js

## Paso 1 — Instalar MySQL

1. Descarga e instala **MySQL Server 8.0+** desde [dev.mysql.com](https://dev.mysql.com/downloads/mysql/).
2. Durante la instalación, define una contraseña para el usuario `root`.
3. Abre **MySQL Workbench** y crea una conexión local:
   - **Hostname:** `127.0.0.1`
   - **Port:** `3306`
   - **Username:** `root` (o un usuario dedicado)
   - **Password:** la que configuraste

## Paso 2 — Crear la base de datos

1. En Workbench, abre una nueva pestaña SQL (`File → Open SQL Script`).
2. Carga el archivo `database/schema.sql` de este proyecto.
3. Ejecuta el script completo (`⚡ Execute` o `Ctrl+Shift+Enter`).
4. Verifica en el panel izquierdo que exista la base `visa_bot_db` con las tablas:
   - `clientes`
   - `credenciales_embajada`
   - `preferencias_cita`
   - `logs_telemetria`

## Paso 3 — (Opcional) Usuario dedicado para la app

```sql
CREATE USER IF NOT EXISTS 'visa_bot_app'@'localhost' IDENTIFIED BY 'TuPasswordSegura123!';
GRANT SELECT, INSERT, UPDATE, DELETE ON visa_bot_db.* TO 'visa_bot_app'@'localhost';
FLUSH PRIVILEGES;
```

Usa este usuario en producción en lugar de `root`.

## Paso 4 — Configurar variables de entorno del backend

1. Ve a la carpeta `backend/`:

   ```bash
   cd backend
   cp .env.example .env
   ```

2. Edita `.env` con tus credenciales reales:

   ```env
   DB_HOST=127.0.0.1
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=tu_password_mysql
   DB_NAME=visa_bot_db

   PORT=4000
   NODE_ENV=development
   ENCRYPTION_KEY=clave_secreta_de_32_caracteres_min
   CORS_ORIGIN=http://localhost:5173
   ```

3. **ENCRYPTION_KEY:** debe tener al menos 32 caracteres. Se usa para cifrar las contraseñas del portal de la embajada antes de guardarlas en `credenciales_embajada`.

## Paso 5 — Instalar dependencias e iniciar el backend

```bash
cd backend
npm install
npm run dev
```

Deberías ver en consola:

```
✅ Conexión a MySQL establecida correctamente.
🚀 API VISA-BOT escuchando en http://localhost:4000
```

Prueba el health check:

```bash
curl http://localhost:4000/api/v1/health
```

## Paso 6 — Iniciar el frontend React

En otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abre `http://localhost:5173` en el navegador.

## Paso 7 — Verificar la conexión end-to-end

1. En el formulario **Adelanto de Cita**, registra un cliente de prueba.
2. En MySQL Workbench ejecuta:

   ```sql
   USE visa_bot_db;
   SELECT c.*, p.sede_consular
   FROM clientes c
   LEFT JOIN preferencias_cita p ON p.cliente_id = c.id
   ORDER BY c.id DESC
   LIMIT 5;
   ```

3. En el **Dashboard**, confirma que el cliente aparece con estado `IDLE`.

## Solución de problemas frecuentes

| Error | Causa probable | Solución |
|-------|----------------|----------|
| `ECONNREFUSED 127.0.0.1:3306` | MySQL no está corriendo | Inicia el servicio MySQL desde Servicios de Windows |
| `Access denied for user` | Usuario/contraseña incorrectos | Revisa `DB_USER` y `DB_PASSWORD` en `.env` |
| `Unknown database 'visa_bot_db'` | No ejecutaste `schema.sql` | Ejecuta el script en Workbench |
| CORS bloqueado en el navegador | Origen del frontend distinto | Ajusta `CORS_ORIGIN` en `.env` |
| `ENCRYPTION_KEY` inválida | Clave muy corta | Usa mínimo 32 caracteres |

## Arquitectura de conexión

```
React (Vite :5173)
    │  Axios HTTP
    ▼
Express API (:4000)
    │  Sequelize ORM
    ▼
MySQL (:3306) — visa_bot_db
```

El ORM Sequelize traduce los modelos JavaScript a consultas SQL y gestiona las relaciones entre `clientes`, `credenciales_embajada`, `preferencias_cita` y `logs_telemetria`.
