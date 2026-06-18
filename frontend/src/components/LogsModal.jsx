import { useEffect, useState } from 'react';
import { obtenerLogs } from '../services/api';

const ESTADO_COLORS = {
  SUCCESS: 'text-emerald-700 bg-emerald-50',
  FAILURE: 'text-red-700 bg-red-50',
  CIRCUIT_OPEN: 'text-orange-700 bg-orange-50',
  INFO: 'text-slate-600 bg-slate-50',
};

export default function LogsModal({ cliente, onClose }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!cliente) return;
    setLoading(true);
    obtenerLogs(cliente.id)
      .then((res) => setLogs(res.data))
      .catch(() => setError('No se pudieron cargar los logs.'))
      .finally(() => setLoading(false));
  }, [cliente]);

  if (!cliente) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <div
        className="max-h-[80vh] w-full max-w-2xl overflow-hidden rounded-xl bg-white shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h3 className="text-lg font-semibold text-slate-900">Logs de Telemetría</h3>
            <p className="text-sm text-slate-500">
              {cliente.nombres} {cliente.apellidos} — {cliente.pasaporte}
            </p>
          </div>
          <button onClick={onClose} className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-600">
            ✕
          </button>
        </div>

        <div className="overflow-y-auto p-6" style={{ maxHeight: 'calc(80vh - 80px)' }}>
          {loading && <p className="text-sm text-slate-500">Cargando logs...</p>}
          {error && <p className="text-sm text-red-600">{error}</p>}
          {!loading && !error && logs.length === 0 && (
            <p className="text-sm text-slate-500">Sin eventos registrados aún.</p>
          )}
          <div className="space-y-3">
            {logs.map((log) => (
              <div key={log.id} className="rounded-lg border border-slate-200 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs text-slate-400">
                    {new Date(log.timestamp).toLocaleString('es-PE')}
                  </span>
                  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${ESTADO_COLORS[log.estado_evento]}`}>
                    {log.estado_evento}
                  </span>
                  <span className="text-xs font-mono text-slate-500">{log.latencia_ms}ms</span>
                </div>
                <p className="mt-1 text-sm font-medium text-slate-800">
                  {log.modulo} → {log.accion}
                </p>
                {log.detalles && (
                  <pre className="mt-2 overflow-x-auto rounded bg-slate-50 p-2 text-xs text-slate-600">
                    {JSON.stringify(log.detalles, null, 2)}
                  </pre>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
