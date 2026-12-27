import { API_BASE } from '@/globals'
import type { ApiError } from '@/shared/types/api'

export class ApiRequestError extends Error {
  readonly code: string
  readonly status: number

  constructor(code: string, message: string, status: number) {
    super(message)
    this.code = code
    this.status = status
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  keepalive?: boolean // still sent while the page is closing
}

async function apiFetch<T>(path: string, { method = 'GET', body, keepalive }: RequestOptions = {}) {
  const headers: Record<string, string> = {}
  if (method !== 'GET') headers['X-Zeno-CSRF'] = '1'
  // The browser sets the multipart boundary itself for FormData.
  const form = body instanceof FormData
  if (body !== undefined && !form) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      keepalive,
      headers,
      credentials: 'include',
      body: form ? body : body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiRequestError('network_error', 'Network error', 0)
  }

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as ApiError | null
    throw new ApiRequestError(
      payload?.error.code ?? 'unknown',
      payload?.error.message ?? response.statusText,
      response.status,
    )
  }
  return (response.status === 204 ? undefined : await response.json()) as T
}

export function useApi() {
  return apiFetch
}
