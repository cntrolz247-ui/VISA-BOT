import Cliente from './Cliente.js';
import CredencialEmbajada from './CredencialEmbajada.js';
import PreferenciaCita from './PreferenciaCita.js';
import LogTelemetria from './LogTelemetria.js';

Cliente.hasOne(CredencialEmbajada, { foreignKey: 'cliente_id', as: 'credencial' });
CredencialEmbajada.belongsTo(Cliente, { foreignKey: 'cliente_id', as: 'cliente' });

Cliente.hasOne(PreferenciaCita, { foreignKey: 'cliente_id', as: 'preferencia' });
PreferenciaCita.belongsTo(Cliente, { foreignKey: 'cliente_id', as: 'cliente' });

Cliente.hasMany(LogTelemetria, { foreignKey: 'cliente_id', as: 'logs' });
LogTelemetria.belongsTo(Cliente, { foreignKey: 'cliente_id', as: 'cliente' });

export {
  Cliente,
  CredencialEmbajada,
  PreferenciaCita,
  LogTelemetria,
};
