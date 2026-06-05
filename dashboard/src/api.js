const API = '/api/v1'

export function getAdminId() {
  return localStorage.getItem('footino_admin_id')
}

export function setAdminId(id) {
  localStorage.setItem('footino_admin_id', id)
}

export async function api(path, options = {}) {
  const adminId = getAdminId()
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-Admin-Id': adminId || '',
      ...(options.headers || {}),
    },
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : res.statusText)
  return data
}
