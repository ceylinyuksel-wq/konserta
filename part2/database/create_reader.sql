-- Read-only account for the SQL Assistant.
-- Run once in MySQL Workbench as root, after creating konserta_db.
-- Replace the password first, and use the same one in main.py or .env.

CREATE USER IF NOT EXISTS 'konserta_reader'@'localhost'
IDENTIFIED BY 'REPLACE_WITH_YOUR_PASSWORD';

GRANT SELECT ON konserta_db.* TO 'konserta_reader'@'localhost';

-- Expected: only USAGE and SELECT
SHOW GRANTS FOR 'konserta_reader'@'localhost';
