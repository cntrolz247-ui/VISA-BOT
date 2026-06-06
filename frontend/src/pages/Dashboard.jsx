import { useCallback, useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import KpiCard from '../components/KpiCard';
import EstadoBadge from '../components/EstadoBadge';
import LogsModal from '../components/LogsModal';
import { listarClientes, obtenerKpis, toggleMonitoreo } from '../services/api';

function formatRango(pref) {
  if (!pref) return '—';
  return `${pref.fecha_inicio_rango} → ${pref.fecha_fin_rango}`;
}

export default function Dashboard() {
  const location = useLocation();
  const [kpis, setKpis] = useState(null);
  const [clientes, setClientes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(location.state?.registered ? 'Cliente registrado correctamente.' : '');
  const [logsCliente, setLogsCliente] = useState(null);
  const [actionLoading, setActionLoading] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      const [kpisRes, clientesRes] = await Promise.all([obtenerKpis(), listarClientes()]);
      setKpis(kpisRes.data);
      setClientes(clientesRes.data);
      setError('');
    } catch {
      setError('No se pudo conectar con la API. Verifica que el backend esté corriendo.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(''), 4000);
      return () => clearTimeout(t);
    }
  }, [toast]);

  const handleToggle = async (cliente) => {
    setActionLoading(cliente.id);
    try {
      await toggleMonitoreo(cliente.id);
      await fetchData();
    } catch {
      setError('Error al cambiar el estado del bot.');
    } finally {
      setActionLoading(null);
    }
  };

  const isActivo = (estado) => ['MONITORING', 'BOOKING', 'RECOVERING'].includes(estado);

  return (
    <div>
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Dashboard de Monitoreo</h2>
          <p className="mt-1 text-sm text-slate-500">
            Vista centralizada del estado de cada solicitante. Actualización cada 10s.
          </p>
        </div>
        <button onClick={fetchData} className="btn-secondary">
          ↻ Actualizar
        </button>
      </div>

      {toast && (
        <div className="mb-6 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {toast}
        </div>
      )}

      {error && (
        <div className="mb-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* KPIs */}
      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Total Clientes" value={kpis?.total_clientes} icon="👥" color="slate" />
        <KpiCard title="En Monitoreo Activo" value={kpis?.en_monitoreo_activo} icon="🔍" color="blue" subtitle="Buscando citas" />
        <KpiCard title="Citas Conseguidas" value={kpis?.citas_conseguidas} icon="✅" color="green" />
        <KpiCard title="Bots Detenidos" value={kpis?.bots_detenidos} icon="🛑" color="red" subtitle="Circuit breaker" />
      </div>

      {/* Tabla */}
      <div className="section-card overflow-hidden p-0">
        <div className="border-b border-slate-200 px-6 py-4">
          <h3 className="text-base font-semibold text-slate-800">Clientes Registrados</h3>
        </div>

        {loading ? (
          <p className="px-6 py-8 text-sm text-slate-500">Cargando clientes...</p>
        ) : clientes.length === 0 ? (
          <p className="px-6 py-8 text-sm text-slate-500">
            No hay clientes registrados. Ve a &quot;Adelanto de Cita&quot; para agregar uno.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-6 py-3">Solicitante</th>
                  <th className="px-6 py-3">Pasaporte</th>
                  <th className="px-6 py-3">Sede</th>
                  <th className="px-6 py-3">Rango Deseado</th>
                  <th className="px-6 py-3">Estado Actual</th>
                  <th className="px-6 py-3 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {clientes.map((c) => (
                  <tr key={c.id} className="transition hover:bg-slate-50/80">
                    <td className="px-6 py-4">
                      <p className="font-medium text-slate-900">{c.nombres} {c.apellidos}</p>
                      <p className="text-xs text-slate-500">{c.correo}</p>
                    </td>
                    <td className="px-6 py-4 font-mono text-xs">{c.pasaporte}</td>
                    <td className="px-6 py-4">{c.preferencia?.sede_consular || '—'}</td>
                    <td className="px-6 py-4 text-xs text-slate-600">{formatRango(c.preferencia)}</td>
                    <td className="px-6 py-4">
                      <EstadoBadge estado={c.estado_monitoreo} />
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={() => handleToggle(c)}
                          disabled={actionLoading === c.id || c.estado_monitoreo === 'SUCCESS'}
                          className="btn-secondary text-xs"
                        >
                          {actionLoading === c.id
                            ? '...'
                            : isActivo(c.estado_monitoreo)
                              ? '⏸ Pausar'
                              : '▶ Reanudar'}
                        </button>
                        <button
                          onClick={() => setLogsCliente(c)}
                          className="btn-secondary text-xs"
                        >
                          📋 Logs
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <LogsModal cliente={logsCliente} onClose={() => setLogsCliente(null)} />
    </div>
  );
}
