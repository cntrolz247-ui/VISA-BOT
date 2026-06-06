export function errorHandler(err, req, res, _next) {
  console.error('[API Error]', err);

  if (err.name === 'SequelizeUniqueConstraintError') {
    const field = err.errors?.[0]?.path || 'campo';
    return res.status(409).json({
      success: false,
      message: `Ya existe un registro con ese ${field}.`,
    });
  }

  if (err.name === 'SequelizeValidationError') {
    return res.status(400).json({
      success: false,
      message: 'Datos de entrada inválidos.',
      errors: err.errors.map((e) => ({ field: e.path, message: e.message })),
    });
  }

  const status = err.status || 500;
  res.status(status).json({
    success: false,
    message: err.message || 'Error interno del servidor.',
  });
}
