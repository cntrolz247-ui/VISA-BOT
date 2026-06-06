import { DataTypes } from 'sequelize';
import sequelize from '../config/database.js';

const PreferenciaCita = sequelize.define('PreferenciaCita', {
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
  sede_consular: {
    type: DataTypes.STRING(80),
    allowNull: false,
  },
  fecha_inicio_rango: {
    type: DataTypes.DATEONLY,
    allowNull: false,
  },
  fecha_fin_rango: {
    type: DataTypes.DATEONLY,
    allowNull: false,
  },
}, {
  tableName: 'preferencias_cita',
});

export default PreferenciaCita;
