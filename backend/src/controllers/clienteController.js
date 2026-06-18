import sequelize from '../config/database.js';
import {
  Cliente,
  CredencialEmbajada,
  PreferenciaCita,
  LogTelemetria,
} from '../models/index.js';
import { encryptPassword } from '../utils/encryption.js';

const includeRelations = [
  { model: CredencialEmbajada, as: 'credencial', attributes: ['id', 'email_embajada'] },
  { model: PreferenciaCita, as: 'preferencia' },
];

function formatCliente(cliente) {
  const json = cliente.toJSON();
  if (json.credencial) {
    delete json.credencial.password_embajada_cifrada;
  }
  return json;
}

export async function crearCliente(req, res, next) {
  const transaction = await sequelize.transaction();
  try {
    const {
      datos_personales: datos,
      credenciales_embajada: credenciales,
      preferencias_cita: preferencias,
    } = req.body;

    const cliente = await Cliente.create({
      nombres: datos.nombres,
      apellidos: datos.apellidos,
      correo: datos.correo,
      telefono: datos.telefono,
      pasaporte: datos.pasaporte,
      fecha_nacimiento: datos.fecha_nacimiento,
      nacionalidad: datos.nacionalidad || 'PER',
      estado_monitoreo: 'IDLE',
    }, { transaction });

    await CredencialEmbajada.create({
      cliente_id: cliente.id,
      email_embajada: credenciales.email_embajada,
      password_embajada_cifrada: encryptPassword(credenciales.password_embajada),
    }, { transaction });

    await PreferenciaCita.create({
      cliente_id: cliente.id,
      sede_consular: preferencias.sede_consular,
      fecha_inicio_rango: preferencias.fecha_inicio_rango,
      fecha_fin_rango: preferencias.fecha_fin_rango,
    }, { transaction });

    await LogTelemetria.create({
      cliente_id: cliente.id,
      modulo: 'api.admin',
      accion: 'cliente.registrado',
      latencia_ms: 0,
      estado_evento: 'INFO',
      detalles: { sede: preferencias.sede_consular },
    }, { transaction });

    await transaction.commit();

    const completo = await Cliente.findByPk(cliente.id, { include: includeRelations });
    res.status(201).json({
      success: true,
      message: 'Cliente registrado correctamente.',
      data: formatCliente(completo),
    });
  } catch (error) {
    await transaction.rollback();
    next(error);
  }
}

export async function listarClientes(req, res, next) {
  try {
    const clientes = await Cliente.findAll({
      include: includeRelations,
      order: [['fecha_registro', 'DESC']],
    });
    res.json({
      success: true,
      data: clientes.map(formatCliente),
    });
  } catch (error) {
    next(error);
  }
}

export async function obtenerCliente(req, res, next) {
  try {
    const cliente = await Cliente.findByPk(req.params.id, { include: includeRelations });
    if (!cliente) {
      return res.status(404).json({ success: false, message: 'Cliente no encontrado.' });
    }
    res.json({ success: true, data: formatCliente(cliente) });
  } catch (error) {
    next(error);
  }
}

export async function toggleMonitoreo(req, res, next) {
  try {
    const cliente = await Cliente.findByPk(req.params.id);
    if (!cliente) {
      return res.status(404).json({ success: false, message: 'Cliente no encontrado.' });
    }

    const estadoAnterior = cliente.estado_monitoreo;
    const pausar = ['MONITORING', 'BOOKING', 'RECOVERING'].includes(estadoAnterior);
    const nuevoEstado = pausar ? 'STOPPED' : 'MONITORING';

    await cliente.update({ estado_monitoreo: nuevoEstado });

    await LogTelemetria.create({
      cliente_id: cliente.id,
      modulo: 'api.admin',
      accion: pausar ? 'bot.pausado' : 'bot.reanudado',
      latencia_ms: 0,
      estado_evento: 'INFO',
      detalles: { estado_anterior: estadoAnterior, estado_nuevo: nuevoEstado },
    });

    res.json({
      success: true,
      message: pausar ? 'Bot pausado.' : 'Bot reanudado.',
      data: { id: cliente.id, estado_monitoreo: nuevoEstado },
    });
  } catch (error) {
    next(error);
  }
}

export async function obtenerLogsCliente(req, res, next) {
  try {
    const logs = await LogTelemetria.findAll({
      where: { cliente_id: req.params.id },
      order: [['timestamp', 'DESC']],
      limit: 50,
    });
    res.json({ success: true, data: logs });
  } catch (error) {
    next(error);
  }
}
