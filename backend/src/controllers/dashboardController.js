import { Op } from 'sequelize';
import { Cliente } from '../models/index.js';

export async function obtenerKpis(req, res, next) {
  try {
    const [
      totalClientes,
      enMonitoreo,
      citasExitosas,
      botsDetenidos,
    ] = await Promise.all([
      Cliente.count(),
      Cliente.count({
        where: {
          estado_monitoreo: { [Op.in]: ['MONITORING', 'BOOKING', 'RECOVERING'] },
        },
      }),
      Cliente.count({ where: { estado_monitoreo: 'SUCCESS' } }),
      Cliente.count({ where: { estado_monitoreo: 'STOPPED' } }),
    ]);

    res.json({
      success: true,
      data: {
        total_clientes: totalClientes,
        en_monitoreo_activo: enMonitoreo,
        citas_conseguidas: citasExitosas,
        bots_detenidos: botsDetenidos,
      },
    });
  } catch (error) {
    next(error);
  }
}
