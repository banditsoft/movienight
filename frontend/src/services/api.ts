import axios, { AxiosError } from 'axios'

const TOKEN_KEY = 'movienight_token'
const ACTIVE_GROUP_KEY = 'movienight_active_group_id'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function getStoredGroupId(): number | null {
  try {
    const raw = localStorage.getItem(ACTIVE_GROUP_KEY)
    if (!raw) return null
    const parsed = Number(raw)
    return Number.isInteger(parsed) && parsed > 0 ? parsed : null
  } catch {
    return null
  }
}

export function setStoredGroupId(groupId: number | null): void {
  try {
    if (groupId !== null && Number.isInteger(groupId) && groupId > 0) {
      localStorage.setItem(ACTIVE_GROUP_KEY, String(groupId))
    } else {
      localStorage.removeItem(ACTIVE_GROUP_KEY)
    }
  } catch {
    // ignore storage errors
  }
}

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  const groupId = getStoredGroupId()
  if (groupId !== null && !config.headers['X-Group-Id']) {
    config.headers['X-Group-Id'] = String(groupId)
  }
  return config
})

let unauthorizedHandler: (() => void) | null = null
export function onUnauthorized(handler: () => void): void {
  unauthorizedHandler = handler
}

let groupInvalidHandler: ((code: string) => void) | null = null
export function onGroupInvalid(handler: (code: string) => void): void {
  groupInvalidHandler = handler
}

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: string }>) => {
    const reqUrl = error.config?.url || ''
    if (error.response?.status === 401 && !reqUrl.includes('/auth/login')) {
      setStoredToken(null)
      if (unauthorizedHandler) unauthorizedHandler()
    }
    const errCode = error.response?.headers?.['x-error-code'] as string | undefined
    if (
      errCode &&
      (errCode === 'group_not_found' || errCode === 'not_a_group_member' || errCode === 'no_groups') &&
      groupInvalidHandler
    ) {
      groupInvalidHandler(errCode)
    }
    return Promise.reject(error)
  }
)

export function extractApiError(err: unknown, fallback = 'Something went wrong'): string {
  if (axios.isAxiosError(err)) {
    const detail = (err.response?.data as { detail?: unknown } | undefined)?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string }
      if (first?.msg) return first.msg
    }
    return err.message || fallback
  }
  if (err instanceof Error) return err.message
  return fallback
}
