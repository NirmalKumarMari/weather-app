// Thin, typed wrapper around fetch.
//
// Design decision: every failure becomes an ApiError with a `code` and a
// human-readable `message`. The backend already sends errors in a consistent
// shape ({error: {code, message}}); network failures (backend down / offline)
// and timeouts are mapped to codes here, so components only handle one type.
import type { ExportFormat, GeocodeResult, Location, Overview, RecordDetail, RecordInput, VideosResponse, WeatherRecord } from './types'

const API_BASE: string = import.meta.env.VITE_API_BASE ?? ''
// Longer than the backend's worst case (timeout + one retry), so the backend's
// own clearer error message usually arrives first.
const TIMEOUT_MS = 40_000

export class ApiError extends Error {
  code: string
  status: number
  constructor(code: string, message: string, status = 0) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (typeof navigator !== 'undefined' && !navigator.onLine) {
    throw new ApiError('OFFLINE', "You're offline. Reconnect to the internet and try again.")
  }
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)
  let res: Response
  try {
    res = await fetch(API_BASE + path, {
      ...init,
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json', ...(init.headers ?? {}) },
    })
  } catch (e) {
    if ((e as Error).name === 'AbortError') {
      throw new ApiError('TIMEOUT', 'The request took too long. Please try again.')
    }
    throw new ApiError('NETWORK_ERROR', "Can't reach the weather server. Is the backend running on port 8000?")
  } finally {
    clearTimeout(timer)
  }

  if (res.status === 204) return undefined as T
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    const err = body?.error
    throw new ApiError(err?.code ?? 'HTTP_ERROR', err?.message ?? `Request failed (${res.status}).`, res.status)
  }
  return body as T
}

const qs = (params: Record<string, string | number | undefined>) =>
  new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined).map(([k, v]) => [k, String(v)])).toString()

export const api = {
  geocode: (q: string) => request<GeocodeResult>(`/api/geocode?${qs({ q })}`),
  reverseGeocode: (lat: number, lon: number) => request<Location>(`/api/geocode/reverse?${qs({ lat, lon })}`),
  overviewByQuery: (q: string) => request<Overview>(`/api/weather/overview?${qs({ q })}`),
  overviewByCoords: (lat: number, lon: number) => request<Overview>(`/api/weather/overview?${qs({ lat, lon })}`),
  videos: (location: string) => request<VideosResponse>(`/api/videos?${qs({ location })}`),

  listRecords: (q?: string) => request<WeatherRecord[]>(`/api/records${q ? `?${qs({ q })}` : ''}`),
  getRecord: (id: number) => request<RecordDetail>(`/api/records/${id}`),
  createRecord: (data: RecordInput) => request<RecordDetail>('/api/records', { method: 'POST', body: JSON.stringify(data) }),
  updateRecord: (id: number, data: Partial<RecordInput>) => request<RecordDetail>(`/api/records/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  deleteRecord: (id: number) => request<void>(`/api/records/${id}`, { method: 'DELETE' }),
  recordVideos: (id: number) => request<VideosResponse>(`/api/records/${id}/videos`),

  // Exports are plain links: the browser downloads the file (Content-Disposition: attachment).
  exportAllUrl: (format: ExportFormat) => `${API_BASE}/api/export?${qs({ format })}`,
  exportOneUrl: (id: number, format: ExportFormat) => `${API_BASE}/api/records/${id}/export?${qs({ format })}`,
}
