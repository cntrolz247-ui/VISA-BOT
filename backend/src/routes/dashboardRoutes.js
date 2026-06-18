import { Router } from 'express';
import { obtenerKpis } from '../controllers/dashboardController.js';

const router = Router();

router.get('/kpis', obtenerKpis);

export default router;
