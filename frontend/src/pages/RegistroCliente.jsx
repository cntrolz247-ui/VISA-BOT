import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { crearCliente } from '../services/api';

const SEDES = ['Lima', 'Arequipa', 'Cusco', 'Trujillo', 'Chiclayo'];

const INITIAL_FORM = {
  nombres: '',
  apellidos: '',
  correo: '',
  telefono: '',
  pasaporte: '',
  fecha_nacimiento: '',
  nacionalidad: 'PER',
  email_embajada: '',
  password_embajada: '',
  sede_consular: 'Lima',
  fecha_inicio_rango: '',
  fecha_fin_rango: '',
};

function Field({ label, error, children, required }) {
  return (
    <div>
      <label className="mb-1.5 block text-sm font-medium text-slate-700">
        {label}
        {required && <span className="ml-0.5 text-red-500">*</span>}
      </label>
      {children}
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  );
}

export default function RegistroCliente() {
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [serverError, setServerError] = useState('');

  const update = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
    setErrors((prev) => ({ ...prev, [field]: '' }));
    setServerError('');
  };

  const validate = () => {
    const next = {};
    const required = [
      'nombres', 'apellidos', 'correo', 'telefono', 'pasaporte',
      'fecha_nacimiento', 'email_embajada', 'password_embajada',
      'fecha_inicio_rango', 'fecha_fin_rango',
    ];
    required.forEach((f) => {
      if (!form[f]?.trim()) next[f] = 'Campo obligatorio';
    });
    if (form.correo && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.correo)) {
      next.correo = 'Correo inválido';
    }
    if (form.email_embajada && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email_embajada)) {
      next.email_embajada = 'Correo inválido';
    }
    if (form.fecha_inicio_rango && form.fecha_fin_rango && form.fecha_fin_rango < form.fecha_inicio_rango) {
      next.fecha_fin_rango = 'Debe ser posterior a la fecha mínima';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    setServerError('');

    const payload = {
      datos_personales: {
        nombres: form.nombres.trim(),
        apellidos: form.apellidos.trim(),
        correo: form.correo.trim(),
        telefono: form.telefono.trim(),
        pasaporte: form.pasaporte.trim().toUpperCase(),
        fecha_nacimiento: form.fecha_nacimiento,
        nacionalidad: form.nacionalidad.trim(),
      },
      credenciales_embajada: {
        email_embajada: form.email_embajada.trim(),
        password_embajada: form.password_embajada,
      },
      preferencias_cita: {
        sede_consular: form.sede_consular,
        fecha_inicio_rango: form.fecha_inicio_rango,
        fecha_fin_rango: form.fecha_fin_rango,
      },
    };

    try {
      await crearCliente(payload);
      navigate('/', { state: { registered: true } });
    } catch (err) {
      const msg = err.response?.data?.message
        || err.response?.data?.errors?.join(', ')
        || 'Error al registrar el cliente.';
      setServerError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-slate-900">Adelanto de Cita</h2>
        <p className="mt-1 text-sm text-slate-500">
          Registra un solicitante con sus credenciales del portal y preferencias de búsqueda.
        </p>
      </div>

      {serverError && (
        <div className="mb-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {serverError}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Datos Personales */}
        <section className="section-card">
          <h3 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-800">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-100 text-sm text-brand-700">1</span>
            Datos Personales
          </h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Nombres" error={errors.nombres} required>
              <input className="input-field" value={form.nombres} onChange={update('nombres')} placeholder="María" />
            </Field>
            <Field label="Apellidos" error={errors.apellidos} required>
              <input className="input-field" value={form.apellidos} onChange={update('apellidos')} placeholder="García López" />
            </Field>
            <Field label="Pasaporte" error={errors.pasaporte} required>
              <input className="input-field uppercase" value={form.pasaporte} onChange={update('pasaporte')} placeholder="PE1234567" />
            </Field>
            <Field label="Teléfono" error={errors.telefono} required>
              <input className="input-field" value={form.telefono} onChange={update('telefono')} placeholder="+51987654321" />
            </Field>
            <Field label="Correo electrónico" error={errors.correo} required>
              <input type="email" className="input-field" value={form.correo} onChange={update('correo')} placeholder="correo@ejemplo.com" />
            </Field>
            <Field label="Fecha de nacimiento" error={errors.fecha_nacimiento} required>
              <input type="date" className="input-field" value={form.fecha_nacimiento} onChange={update('fecha_nacimiento')} />
            </Field>
            <Field label="Nacionalidad">
              <input className="input-field" value={form.nacionalidad} onChange={update('nacionalidad')} placeholder="PER" />
            </Field>
          </div>
        </section>

        {/* Credenciales Embajada */}
        <section className="section-card">
          <h3 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-800">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-100 text-sm text-brand-700">2</span>
            Credenciales del Portal de la Embajada
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Credenciales de acceso a ais.usvisa-info.com. Se almacenan cifradas en la base de datos.
          </p>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Correo de acceso al portal" error={errors.email_embajada} required>
              <input type="email" className="input-field" value={form.email_embajada} onChange={update('email_embajada')} />
            </Field>
            <Field label="Contraseña del portal" error={errors.password_embajada} required>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  className="input-field pr-10"
                  value={form.password_embajada}
                  onChange={update('password_embajada')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-slate-500 hover:text-slate-700"
                >
                  {showPassword ? 'Ocultar' : 'Mostrar'}
                </button>
              </div>
            </Field>
          </div>
        </section>

        {/* Preferencias */}
        <section className="section-card">
          <h3 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-800">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-100 text-sm text-brand-700">3</span>
            Preferencias de Búsqueda
          </h3>
          <div className="grid gap-4 sm:grid-cols-3">
            <Field label="Sede Consular" required>
              <select className="input-field" value={form.sede_consular} onChange={update('sede_consular')}>
                {SEDES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </Field>
            <Field label="Fecha mínima deseada" error={errors.fecha_inicio_rango} required>
              <input type="date" className="input-field" value={form.fecha_inicio_rango} onChange={update('fecha_inicio_rango')} />
            </Field>
            <Field label="Fecha máxima deseada" error={errors.fecha_fin_rango} required>
              <input type="date" className="input-field" value={form.fecha_fin_rango} onChange={update('fecha_fin_rango')} />
            </Field>
          </div>
        </section>

        <div className="flex justify-end gap-3">
          <button type="button" className="btn-secondary" onClick={() => navigate('/')}>
            Cancelar
          </button>
          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Registrando...' : 'Registrar Cliente'}
          </button>
        </div>
      </form>
    </div>
  );
}
