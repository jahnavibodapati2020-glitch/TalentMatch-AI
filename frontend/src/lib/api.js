export const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api'
).replace(/\/+$/, '')

export function getSession() {
  try {
    const user = JSON.parse(localStorage.getItem('user') || 'null')
    const token = localStorage.getItem('token')
    if (user && token) return { user, token }
  } catch {
    clearSession()
    return null
  }
  return null
}

export function saveSession(user, token) {
  localStorage.setItem('user', JSON.stringify(user))
  localStorage.setItem('token', token)
}

export function clearSession() {
  localStorage.removeItem('user')
  localStorage.removeItem('token')
}

export async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers || {})
  const session = getSession()
  if (session && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${session.token}`)
  }
  if (options.body && !(options.body instanceof FormData) &&
      !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers
  })
  const data = response.status === 204 ? null : await response.json()
  if (!response.ok) {
    throw new Error(data?.error || 'The request could not be completed.')
  }
  return data
}

export async function downloadFile(path, fallbackName) {
  const session = getSession()
  const response = await fetch(`${API_BASE}${path}`, {
    headers: session
      ? { Authorization: `Bearer ${session.token}` }
      : {}
  })
  if (!response.ok) {
    const data = await response.json()
    throw new Error(data.error || 'The file could not be downloaded.')
  }

  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = fallbackName
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
