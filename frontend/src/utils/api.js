import axios from 'axios'

// Empty base in dev: Vite proxies /api to FastAPI (see vite.config.js).
// In production VITE_API_URL points at the deployed backend.
const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 15000,
})

/** Turn an axios failure into something worth showing a user. */
function toMessage(error) {
  if (error.response) {
    const { status, data } = error.response
    if (status === 404) return 'Not found.'
    if (status === 503) return data?.detail || 'The data service is unavailable.'
    return data?.detail || `Request failed (${status}).`
  }
  if (error.code === 'ECONNABORTED') return 'The request timed out.'
  return 'Could not reach the server. Is the backend running?'
}

async function get(path, params, token) {
  try {
    const { data } = await client.get(path, { params, headers: authHeader(token) })
    return data
  } catch (error) {
    throw new Error(toMessage(error))
  }
}

function authHeader(token) {
  return token ? { Authorization: `Bearer ${token}` } : undefined
}

async function post(path, body, token) {
  try {
    const { data } = await client.post(path, body, { headers: authHeader(token) })
    return data
  } catch (error) {
    throw new Error(toMessage(error))
  }
}

async function put(path, body, token) {
  try {
    const { data } = await client.put(path, body, { headers: authHeader(token) })
    return data
  } catch (error) {
    throw new Error(toMessage(error))
  }
}

async function del(path, token) {
  try {
    await client.delete(path, { headers: authHeader(token) })
  } catch (error) {
    throw new Error(toMessage(error))
  }
}

export const api = {
  searchNetas: (params) => get('/api/netas/search', params),
  getNeta: (id) => get(`/api/netas/${id}`),
  getAttendance: (id) => get(`/api/netas/${id}/attendance`),
  getCriminalCases: (id) => get(`/api/netas/${id}/criminal`),
  getAssets: (id) => get(`/api/netas/${id}/assets`),
  getMplads: (id) => get(`/api/netas/${id}/mplads`),
  getPromises: (id) => get(`/api/netas/${id}/promises`),
  getMedia: (id) => get(`/api/netas/${id}/media`),
  getElections: (id) => get(`/api/netas/${id}/elections`),
  getActivity: (id, params) => get(`/api/netas/${id}/activity`, params),
  getStates: () => get('/api/stats/states'),
  getParties: () => get('/api/stats/parties'),
  getCounts: () => get('/api/stats/counts'),

  getAiQuota: (token) => get('/api/ai/quota', undefined, token),
  askAi: (netaId, question, token) =>
    post('/api/ai/chat', { neta_id: netaId, question }, token),

  getScorecard: (netaId, token) => get(`/api/users/scorecard/${netaId}`, undefined, token),
  saveScorecard: (body, token) => put('/api/users/scorecard', body, token),
  deleteScorecard: (netaId, token) => del(`/api/users/scorecard/${netaId}`, token),

  adminWhoami: (token) => get('/api/admin/whoami', undefined, token),
  adminListMedia: (netaId, token) => get(`/api/admin/media/${netaId}`, undefined, token),
  adminAddMedia: (body, token) => post('/api/admin/media', body, token),
  adminDeleteMedia: (id, token) => del(`/api/admin/media/${id}`, token),
}
