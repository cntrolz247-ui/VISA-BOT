import { DataTypes } from 'sequelize';
import sequelize from '../config/database.js';

const ESTADOS = ['IDLE', 'MONITORING', 'BOOKING', 'RECOVERING', 'SUCCESS', 'STOPPED'];

const Cliente = sequelize.define('Cliente', {
  id: {
    type: DataTypes.INTEGER.UNSIGNED,
    autoIncrement: true,
    primaryKey: true,
  },
  nombres: {
    type: DataTypes.STRING(100),
    allowNull: false,
  },
  apellidos: {
    type: DataTypes.STRING(100),
    allowNull: false,
  },
  correo: {
    type: DataTypes.STRING(150),
    allowNull: false,
    unique: true,
  },
  telefono: {
    type: DataTypes.STRING(30),
    allowNull: false,
  },
  pasaporte: {
    type: DataTypes.STRING(30),
    allowNull: false,
    unique: true,
  },
  fecha_nacimiento: {
    type: DataTypes.DATEONLY,
    allowNull: false,
  },
  nacionalidad: {
    type: DataTypes.STRING(60),
    allowNull: false,
    defaultValue: 'PER',
  },
  estado_monitoreo: {
    type: DataTypes.ENUM(...ESTADOS),
    allowNull: false,
    defaultValue: 'IDLE',
  },
}, {
  tableName: 'clientes',
  timestamps: true,
  createdAt: 'fecha_registro',
  updatedAt: 'updated_at',
});

export { ESTADOS };
export default Cliente;
