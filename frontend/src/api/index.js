const API_BASE = import.meta.env.VITE_API_BASE || ''

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: options.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `请求失败：${response.status}`)
  }
  return data
}

export const api = {
  health: () => request('/api/health'),
  search: (payload) => request('/api/search', { method: 'POST', body: JSON.stringify(payload) }),
  chat: (payload) => request('/api/chat', { method: 'POST', body: JSON.stringify(payload) }),
  workflow: () => request('/api/workflows?equipment_type=摩托车发动机&maintenance_level=常规检修'),
  createCase: (payload) => request('/api/cases', { method: 'POST', body: JSON.stringify(payload) }),
  cases: (status = '') => request(`/api/cases${status ? `?status=${status}` : ''}`),
  approveCase: (id) => request(`/api/cases/${id}/approve`, { method: 'POST' }),
  rejectCase: (id) => request(`/api/cases/${id}/reject`, { method: 'POST' }),
  feedback: (payload) => request('/api/feedback', { method: 'POST', body: JSON.stringify(payload) }),
  diagnose: (file) => {
    const body = new FormData()
    body.append('file', file)
    return request('/api/vision/diagnose', { method: 'POST', body })
  }
}

