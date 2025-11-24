-- RegSight Watcher Database Initialization
-- This script is automatically executed when the MySQL container starts (Docker Compose only)
-- Production databases on DigitalOcean are provisioned automatically

-- Set character set and collation for proper text handling
ALTER DATABASE regsight_watcher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Grant privileges to application user (redundant but explicit)
GRANT ALL PRIVILEGES ON regsight_watcher.* TO 'regsight'@'%';
FLUSH PRIVILEGES;

-- Create timezone table support (optional, for timezone conversions)
-- Note: This may not be needed if using UTC throughout
-- Uncomment if you need timezone conversion support:
-- SELECT 1;
