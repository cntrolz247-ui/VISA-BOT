-- =============================================================================
-- VISA-BOT — Esquema relacional para MySQL Workbench
-- Ejecutar este script completo en una nueva conexión MySQL 8.0+
-- =============================================================================

CREATE DATABASE IF NOT EXISTS visa_bot_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE visa_bot_db;

-- -----------------------------------------------------------------------------
-- Tabla: clientes
-- Solicitantes registrados para adelanto automático de cita
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clientes (
  id                INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombres           VARCHAR(100)  NOT NULL,
  apellidos         VARCHAR(100)  NOT NULL,
  correo            VARCHAR(150)  NOT NULL,
  telefono          VARCHAR(30)   NOT NULL,
  pasaporte         VARCHAR(30)   NOT NULL,
  fecha_nacimiento  DATE          NOT NULL,
  nacionalidad      VARCHAR(60)   NOT NULL DEFAULT 'PER',
  estado_monitoreo  ENUM(
                      'IDLE',
                      'MONITORING',
                      'BOOKING',
                      'RECOVERING',
                      'SUCCESS',
                      'STOPPED'
                    ) NOT NULL DEFAULT 'IDLE',
  fecha_registro    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at        DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_clientes_correo (correo),
  UNIQUE KEY uq_clientes_pasaporte (pasaporte),
  INDEX idx_clientes_estado (estado_monitoreo),
  INDEX idx_clientes_fecha_registro (fecha_registro)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabla: credenciales_embajada
-- Credenciales del portal ais.usvisa-info.com (contraseña cifrada)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS credenciales_embajada (
  id                       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  cliente_id               INT UNSIGNED NOT NULL,
  email_embajada           VARCHAR(150) NOT NULL,
  password_embajada_cifrada TEXT        NOT NULL,
  created_at               DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at               DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_credenciales_cliente (cliente_id),
  CONSTRAINT fk_credenciales_cliente
    FOREIGN KEY (cliente_id) REFERENCES clientes(id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabla: preferencias_cita
-- Sede consular y rango de fechas deseadas
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS preferencias_cita (
  id                  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  cliente_id          INT UNSIGNED NOT NULL,
  sede_consular       VARCHAR(80)  NOT NULL,
  fecha_inicio_rango  DATE         NOT NULL,
  fecha_fin_rango     DATE         NOT NULL,
  created_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_preferencias_cliente (cliente_id),
  CONSTRAINT fk_preferencias_cliente
    FOREIGN KEY (cliente_id) REFERENCES clientes(id)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT chk_rango_fechas
    CHECK (fecha_fin_rango >= fecha_inicio_rango)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabla: logs_telemetria
-- Eventos de latencia y estado del bot por cliente
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS logs_telemetria (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  cliente_id    INT UNSIGNED NOT NULL,
  timestamp     DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  modulo        VARCHAR(80)  NOT NULL,
  accion        VARCHAR(120) NOT NULL,
  latencia_ms   DECIMAL(10,2) NOT NULL DEFAULT 0,
  estado_evento ENUM('SUCCESS', 'FAILURE', 'CIRCUIT_OPEN', 'INFO') NOT NULL DEFAULT 'INFO',
  detalles      JSON         NULL,

  INDEX idx_logs_cliente (cliente_id),
  INDEX idx_logs_timestamp (timestamp),
  INDEX idx_logs_estado (estado_evento),
  CONSTRAINT fk_logs_cliente
    FOREIGN KEY (cliente_id) REFERENCES clientes(id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Datos de ejemplo (opcional — comentar si no deseas seed)
-- -----------------------------------------------------------------------------
INSERT INTO clientes (
  nombres, apellidos, correo, telefono, pasaporte,
  fecha_nacimiento, nacionalidad, estado_monitoreo
) VALUES
  ('María', 'García López', 'maria.garcia@correo.com', '+51987654321', 'PE1234567', '1992-03-15', 'PER', 'MONITORING'),
  ('Carlos', 'Rodríguez Vega', 'carlos.rodriguez@correo.com', '+51912345678', 'PE7654321', '1988-11-22', 'PER', 'SUCCESS'),
  ('Ana', 'Torres Mendoza', 'ana.torres@correo.com', '+51955551234', 'PE9988776', '1995-07-08', 'PER', 'STOPPED');

INSERT INTO credenciales_embajada (cliente_id, email_embajada, password_embajada_cifrada)
VALUES
  (1, 'maria.portal@correo.com', 'ENCRYPTED_PLACEHOLDER_1'),
  (2, 'carlos.portal@correo.com', 'ENCRYPTED_PLACEHOLDER_2'),
  (3, 'ana.portal@correo.com', 'ENCRYPTED_PLACEHOLDER_3');

INSERT INTO preferencias_cita (cliente_id, sede_consular, fecha_inicio_rango, fecha_fin_rango)
VALUES
  (1, 'Lima', '2026-07-01', '2026-08-31'),
  (2, 'Lima', '2026-06-01', '2026-06-30'),
  (3, 'Arequipa', '2026-09-01', '2026-10-31');

INSERT INTO logs_telemetria (cliente_id, modulo, accion, latencia_ms, estado_evento, detalles)
VALUES
  (1, 'src.auth', 'auth.login', 5807.98, 'SUCCESS', JSON_OBJECT('detail', 'Login completado')),
  (1, 'src.booking', 'booking.execute', 386.50, 'FAILURE', JSON_OBJECT('detail', 'Cita tomada por otro usuario')),
  (2, 'src.booking', 'booking.execute', 386.50, 'SUCCESS', JSON_OBJECT('detail', 'Reserva confirmada')),
  (3, 'src.orchestrator', 'circuit_breaker.open', 0, 'CIRCUIT_OPEN', JSON_OBJECT('failures', 5, 'max_failures', 5));
