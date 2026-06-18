import app from './app.js';
import { testConnection } from './config/database.js';
import './models/index.js';

const PORT = process.env.PORT || 4000;

async function bootstrap() {
  try {
    await testConnection();
    app.listen(PORT, () => {
      console.log(`🚀 API VISA-BOT escuchando en http://localhost:${PORT}`);
      console.log(`📋 Health: http://localhost:${PORT}/api/v1/health`);
    });
  } catch (error) {
    console.error('❌ No se pudo iniciar el servidor:', error.message);
    process.exit(1);
  }
}

bootstrap();
