import { Router } from 'express';
import clienteRoutes from './clienteRoutes.js';
import dashboardRoutes from './dashboardRoutes.js';

const router = Router();

router.get('/health', (_req, res) => {
  res.json({
    success: true,
    message: 'VISA-BOT API operativa.',
    timestamp: new Date().toISOString(),
  });
});

router.use('/clientes', clienteRoutes);
router.use('/dashboard', dashboardRoutes);

export default router;
