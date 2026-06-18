import { DataTypes } from 'sequelize';
import sequelize from '../config/database.js';

const ESTADOS_EVENTO = ['SUCCESS', 'FAILURE', 'CIRCUIT_OPEN', 'INFO'];

const LogTelemetria = sequelize.define('LogTelemetria', {
  id: {
    type: DataTypes.BIGINT.UNSIGNED,
    autoIncrement: true,
    primaryKey: true,
  },
  cliente_id: {
    type: DataTypes.INTEGER.UNSIGNED,
    allowNull: false,
  },
  timestamp: {
    type: DataTypes.DATE(3),
    allowNull: false,
    defaultValue: DataTypes.NOW,
  },
  modulo: {
    type: DataTypes.STRING(80),
    allowNull: false,
  },
  accion: {
    type: DataTypes.STRING(120),
    allowNull: false,
  },
  latencia_ms: {
    type: DataTypes.DECIMAL(10, 2),
    allowNull: false,
    defaultValue: 0,
  },
  estado_evento: {
    type: DataTypes.ENUM(...ESTADOS_EVENTO),
    allowNull: false,
    defaultValue: 'INFO',
  },
  detalles: {
    type: DataTypes.JSON,
    allowNull: true,
  },
}, {
  tableName: 'logs_telemetria',
  timestamps: false,
});

export default LogTelemetria;
