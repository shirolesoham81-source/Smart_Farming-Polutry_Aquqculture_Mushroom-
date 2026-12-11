-- ==============================================================================
-- AI-Powered Integrated Smart Monitoring System
-- Dedicated MySQL User Provisioning Script (database/setup_user.sql)
-- ==============================================================================
-- Instructions for Database Administrator:
-- 1. By default, provision_database.ps1 automatically injects the password from your .env.
-- 2. If executing manually via MySQL CLI or Workbench:
--    Replace 'YOUR_STRONG_PASSWORD_HERE' with the DB_PASSWORD value from your .env file:
--      mysql -u root -p < database/setup_user.sql
-- ==============================================================================

-- 1. Create Application Database
CREATE DATABASE IF NOT EXISTS `smart_farming_db`
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

-- 2. Create Dedicated Restricted User for localhost and 127.0.0.1 (TCP sockets)
-- Note: MySQL on Windows resolves PyMySQL TCP connections as '127.0.0.1'.
CREATE USER IF NOT EXISTS 'smart_farm_user'@'localhost'
    IDENTIFIED WITH caching_sha2_password BY 'YOUR_STRONG_PASSWORD_HERE';
ALTER USER 'smart_farm_user'@'localhost'
    IDENTIFIED WITH caching_sha2_password BY 'YOUR_STRONG_PASSWORD_HERE';

CREATE USER IF NOT EXISTS 'smart_farm_user'@'127.0.0.1'
    IDENTIFIED WITH caching_sha2_password BY 'YOUR_STRONG_PASSWORD_HERE';
ALTER USER 'smart_farm_user'@'127.0.0.1'
    IDENTIFIED WITH caching_sha2_password BY 'YOUR_STRONG_PASSWORD_HERE';

-- Optional: For remote container/server access
CREATE USER IF NOT EXISTS 'smart_farm_user'@'%'
    IDENTIFIED WITH caching_sha2_password BY 'YOUR_STRONG_PASSWORD_HERE';
ALTER USER 'smart_farm_user'@'%'
    IDENTIFIED WITH caching_sha2_password BY 'YOUR_STRONG_PASSWORD_HERE';

-- 3. Grant Minimum Necessary Privileges Scoped Exclusively to smart_farming_db
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES
    ON `smart_farming_db`.*
    TO 'smart_farm_user'@'localhost';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES
    ON `smart_farming_db`.*
    TO 'smart_farm_user'@'127.0.0.1';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES
    ON `smart_farming_db`.*
    TO 'smart_farm_user'@'%';

-- 4. Apply Changes
FLUSH PRIVILEGES;

-- 5. Verification Query
SELECT User, Host, plugin FROM mysql.user WHERE User = 'smart_farm_user';
