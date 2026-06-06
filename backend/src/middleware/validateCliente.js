const SEDES = ['Lima', 'Arequipa', 'Cusco', 'Trujillo', 'Chiclayo'];

export function validateClientePayload(req, res, next) {
  const { datos_personales, credenciales_embajada, preferencias_cita } = req.body;
  const errors = [];

  if (!datos_personales) {
    errors.push('Falta la sección datos_personales.');
  } else {
    const required = ['nombres', 'apellidos', 'correo', 'telefono', 'pasaporte', 'fecha_nacimiento'];
    required.forEach((field) => {
      if (!datos_personales[field]?.toString().trim()) {
        errors.push(`datos_personales.${field} es obligatorio.`);
      }
    });
    if (datos_personales.correo && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(datos_personales.correo)) {
      errors.push('datos_personales.correo no es válido.');
    }
  }

  if (!credenciales_embajada) {
    errors.push('Falta la sección credenciales_embajada.');
  } else {
    if (!credenciales_embajada.email_embajada?.trim()) {
      errors.push('credenciales_embajada.email_embajada es obligatorio.');
    }
    if (!credenciales_embajada.password_embajada?.trim()) {
      errors.push('credenciales_embajada.password_embajada es obligatorio.');
    }
  }

  if (!preferencias_cita) {
    errors.push('Falta la sección preferencias_cita.');
  } else {
    if (!preferencias_cita.sede_consular?.trim()) {
      errors.push('preferencias_cita.sede_consular es obligatorio.');
    }
    if (!preferencias_cita.fecha_inicio_rango) {
      errors.push('preferencias_cita.fecha_inicio_rango es obligatorio.');
    }
    if (!preferencias_cita.fecha_fin_rango) {
      errors.push('preferencias_cita.fecha_fin_rango es obligatorio.');
    }
    if (
      preferencias_cita.fecha_inicio_rango &&
      preferencias_cita.fecha_fin_rango &&
      preferencias_cita.fecha_fin_rango < preferencias_cita.fecha_inicio_rango
    ) {
      errors.push('La fecha máxima debe ser posterior o igual a la fecha mínima.');
    }
  }

  if (errors.length > 0) {
    return res.status(400).json({ success: false, message: 'Validación fallida.', errors });
  }

  next();
}

export { SEDES };
