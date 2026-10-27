# Database Setup and Administration Guide

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming  
**Document Type:** Database Administration & Configuration Guide  
**Target RDBMS:** MySQL Server 8.0 (Community Edition)  
**Target Database:** `smart_farming_db`  
**Dedicated Application User:** `smart_farm_user`  

---

## 1. Overview & Security Principles

This guide details the procedure for deploying and securing the MySQL 8.0 database backing the smart agriculture monitoring platform.

### Key Security & Integrity Guidelines:
1. **Least-Privilege Application User:** Applications must never connect using the MySQL `root` superuser for normal runtime operations. A dedicated application user (`smart_farm_user`) is provisioned with access scoped exclusively to `smart_farming_db`.
2. **Safe Schema Lifecycle:** Schema definitions use `CREATE TABLE IF NOT EXISTS` and parameterized foreign-key constraints. No destructive commands (`DROP DATABASE`) are executed automatically.
3. **No Hardcoded Credentials:** Passwords are not hardcoded in source files, scripts, or tests. The provisioning script dynamically reads credentials from `.env` and uses the standard `MYSQL_PWD` process environment variable without exposing credentials on the command line.
4. **Graceful Connection Resilience:** The FastAPI backend utilizes SQLAlchemy connection pooling with automatic fallback to an in-memory ring-buffer (`ephemeral_memory`) when MySQL is unreachable. It reports connectivity status gracefully via `/api/v1/health` without exposing database passwords or stack traces.

---

## 2. Administrator Provisioning

### Method 1: Automated Administrator Provisioning (Recommended)

Run the automated database provisioning script using PowerShell. The script reads the target database name, username, and password from your local `.env` file, prompts securely for your MySQL `root` administrator password, and applies the schema safely:

```powershell
cd "C:\Users\SOHAM\Desktop\EDI"
powershell -ExecutionPolicy Bypass -File .\database\provision_database.ps1
```

Or pass `-RootPassword` non-interactively if preferred:
```powershell
powershell -ExecutionPolicy Bypass -File .\database\provision_database.ps1 -RootPassword "<Your-MySQL-Root-Password>"
```

#### What this automated script does:
1. Detects `mysql.exe` in `C:\Program Files\MySQL\MySQL Server 8.0\bin` or the system `PATH`.
2. Parses `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and `DB_PORT` from `.env`.
3. Prompts securely for your MySQL `root` administrator password (or uses `-RootPassword`).
4. Executes user creation using standard process input (`StandardInput`) and the `MYSQL_PWD` environment variable—no passwords appear on the command-line argument list.
5. Provisions `'smart_farm_user'` across `localhost`, `127.0.0.1`, and `%` (resolving Windows TCP loopback vs socket resolution).
6. Grants `SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES` exclusively on `smart_farming_db` to `smart_farm_user`.
7. Initializes all 9 tables and baseline seeds from `database/schema.sql` authenticated as `smart_farm_user`.
8. Executes a verification query confirming table count and species seed count.

---

### Method 2: Manual Administrator Provisioning (Alternative)

If preferred, you can run the SQL statements manually using the MySQL client or MySQL Workbench:

1. Open `database/setup_user.sql`.
2. Replace `'YOUR_STRONG_PASSWORD_HERE'` with your configured `DB_PASSWORD` from `.env`.
3. Execute as MySQL root:
   ```powershell
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database/setup_user.sql
   ```
4. Initialize database schema and seeds as the newly created `smart_farm_user`:
   ```powershell
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u smart_farm_user -p smart_farming_db < database/schema.sql
   ```

---

## 3. Verifying Database Initialization

Verify that all 9 tables exist and seed records are populated:

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u smart_farm_user -p smart_farming_db -e "SHOW TABLES; SELECT id, common_name, scientific_name FROM species LIMIT 5;"
```

Expected output:
```text
+----------------------------+
| Tables_in_smart_farming_db |
+----------------------------+
| alert_notifications        |
| alert_thresholds           |
| domains                    |
| farm_units                 |
| sensor_devices             |
| species                    |
| species_growth_stages      |
| telemetry_readings         |
| weather_logs               |
+----------------------------+
```

---

## 4. Application Environment Configuration (`.env`)

Copy `.env.example` to `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

Ensure the database connection variables in `.env` match your local deployment:

```ini
# MySQL Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_NAME=smart_farming_db
DB_USER=smart_farm_user
DB_PASSWORD=YourSecurePasswordHere
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_RECYCLE=3600
```

---

## 5. Connection Verification via FastAPI

Launch the FastAPI server:

```powershell
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Query the health endpoint:
```powershell
curl http://127.0.0.1:8000/api/v1/health
```

Expected JSON response when MySQL 8.0 is connected:
```json
{
  "status": "healthy",
  "storage_mode": "persistent_mysql",
  "is_persistent": true,
  "app_name": "Integrated Smart Agro-Farming System",
  "environment": "development",
  "database": {
    "status": "connected",
    "storage_mode": "persistent_mysql",
    "is_persistent": true,
    "engine": "mysql-8.0",
    "host": "localhost",
    "database": "smart_farming_db",
    "note": "Operating normally with MySQL persistence"
  },
  "weather_service": {
    "mode": "mock",
    "provider": "open-meteo"
  }
}
```

If MySQL is disconnected or credentials fail, the endpoint returns:
```json
{
  "status": "degraded",
  "storage_mode": "ephemeral_memory",
  "is_persistent": false,
  "app_name": "Integrated Smart Agro-Farming System",
  "environment": "development",
  "database": {
    "status": "disconnected",
    "storage_mode": "ephemeral_memory",
    "is_persistent": false,
    "engine": "mysql-8.0",
    "host": "localhost",
    "database": "smart_farming_db",
    "note": "Access denied: check credentials in .env."
  }
}
```

---

## 6. Running Tests

### Unit Tests
```powershell
py -m pytest tests -v
```

### MySQL Integration & Regression Tests
```powershell
py -m pytest tests/test_mysql_persistence_regression.py -v
```

---

## 7. Troubleshooting

| Error | Root Cause | Solution |
| :--- | :--- | :--- |
| `ERROR at line 1: Unknown command '\$'.` | PowerShell here-string escape issue (`\` followed by backtick `` ` `` and `$`). | Fixed in `database/provision_database.ps1`. Ensure you use the updated script where backticks are escaped with double backticks `` ``$dbName`` ``. |
| `Access denied for user 'smart_farm_user'@'localhost'` | User has not been provisioned in MySQL yet or password in `.env` doesn't match MySQL user grant. | Run `powershell -ExecutionPolicy Bypass -File .\database\provision_database.ps1` as root. |
| `getaddrinfo failed [Errno 11003]` | Passwords containing `@` broke standard URL parsing. | Fixed in `backend/app/core/config.py` using `sqlalchemy.engine.URL.create()`. |
| `Can't connect to MySQL server on '127.0.0.1'` | MySQL Windows Service is stopped. | Run `Start-Service MySQL80` in an administrative PowerShell prompt. |
