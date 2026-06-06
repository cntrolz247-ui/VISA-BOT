import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:4000/api/v1',
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
});

export async function crearCliente(payload) {
  const { data } = await api.post('/clientes', payload);
  return data;
}

export async function listarClientes() {
  const { data } = await api.get('/clientes');
  return data;
}

export async function obtenerKpis() {
  const { data } = await api.get('/dashboard/kpis');
  return data;
}

export async function toggleMonitoreo(clienteId) {
  const { data } = await api.patch(`/clientes/${clienteId}/toggle-monitoreo`);
  return data;
}

export async function obtenerLogs(clienteId) {
  const { data } = await api.get(`/clientes/${clienteId}/logs`);
  return data;
}

export default api;
