import { Router } from 'express';
import {
  crearCliente,
  listarClientes,
  obtenerCliente,
  toggleMonitoreo,
  obtenerLogsCliente,
} from '../controllers/clienteController.js';
import { validateClientePayload } from '../middleware/validateCliente.js';

const router = Router();

router.post('/', validateClientePayload, crearCliente);
router.get('/', listarClientes);
router.get('/:id/logs', obtenerLogsCliente);
router.patch('/:id/toggle-monitoreo', toggleMonitoreo);
router.get('/:id', obtenerCliente);

export default router;
