#!/bin/sh
set -eu

: "${ANALYTICS_DB_PASSWORD:?ANALYTICS_DB_PASSWORD must be set}"

escaped_password=$(printf '%s' "$ANALYTICS_DB_PASSWORD" | sed "s/\\\\/\\\\\\\\/g; s/'/''/g")

mysql --protocol=socket -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
CREATE DATABASE IF NOT EXISTS analytics;
CREATE USER IF NOT EXISTS 'analytics_ro'@'%' IDENTIFIED BY '${escaped_password}';
GRANT SELECT ON analytics.* TO 'analytics_ro'@'%';

USE analytics;
CREATE TABLE IF NOT EXISTS job_events (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  job_id VARCHAR(255) NOT NULL,
  client_id VARCHAR(255) NULL,
  input_format VARCHAR(64) NOT NULL,
  output_format VARCHAR(64) NOT NULL,
  status VARCHAR(64) NOT NULL,
  duration_ms INT NULL,
  input_bytes BIGINT NULL,
  error TEXT NULL,
  created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);
SQL
