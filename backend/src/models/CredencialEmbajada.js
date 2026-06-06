import { DataTypes } from 'sequelize';
import sequelize from '../config/database.js';

const CredencialEmbajada = sequelize.define('CredencialEmbajada', {
  id: {
    type: DataTypes.INTEGER.UNSIGNED,
    autoIncrement: true,
    primaryKey: true,
  },
  cliente_id: {
    type: DataTypes.INTEGER.UNSIGNED,
    allowNull: false,
    unique: true,
  },
  email_embajada: {
    type: DataTypes.STRING(150),
    allowNull: false,
  },
  password_embajada_cifrada: {
    type: DataTypes.TEXT,
    allowNull: false,
  },
}, {
  tableName: 'credenciales_embajada',
});

export default CredencialEmbajada;
