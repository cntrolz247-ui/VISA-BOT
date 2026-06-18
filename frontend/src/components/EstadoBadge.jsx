const ESTADO_CONFIG = {
  IDLE: {
    label: 'En espera',
    className: 'bg-slate-100 text-slate-700 ring-slate-200',
  },
  MONITORING: {
    label: 'Buscando Cita',
    className: 'bg-blue-100 text-blue-800 ring-blue-200 animate-pulse-slow',
  },
  BOOKING: {
    label: 'Reservando...',
    className: 'bg-indigo-100 text-indigo-800 ring-indigo-200 animate-pulse-slow',
  },
  RECOVERING: {
    label: 'Recuperando sesión',
    className: 'bg-orange-100 text-orange-800 ring-orange-200',
  },
  SUCCESS: {
    label: '¡Cita Conseguida!',
    className: 'bg-emerald-100 text-emerald-800 ring-emerald-300 font-semibold',
  },
  STOPPED: {
    label: 'Detenido / Revisar',
    className: 'bg-red-100 text-red-800 ring-red-200',
  },
};

export default function EstadoBadge({ estado }) {
  const config = ESTADO_CONFIG[estado] || ESTADO_CONFIG.IDLE;

  return (
    <span
      className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-medium ring-1 ring-inset ${config.className}`}
    >
      {config.label}
    </span>
  );
}
