// Display helpers: weather icons, unit conversion and formatting.

// WMO weather code -> emoji. Emoji render everywhere with no icon library or
// image requests, and they're readable at any size.
export function weatherIcon(code: number | null | undefined, isDay = true): string {
  if (code == null) return '❔'
  if (code === 0) return isDay ? '☀️' : '🌙'
  if (code === 1) return isDay ? '🌤️' : '🌙'
  if (code === 2) return '⛅'
  if (code === 3) return '☁️'
  if (code === 45 || code === 48) return '🌫️'
  if (code >= 51 && code <= 57) return '🌦️'
  if ((code >= 61 && code <= 67) || (code >= 80 && code <= 82)) return '🌧️'
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return '🌨️'
  if (code >= 95) return '⛈️'
  return '🌡️'
}

export type Unit = 'C' | 'F'

export function temp(c: number | null | undefined, unit: Unit): string {
  if (c == null) return '–'
  const v = unit === 'F' ? (c * 9) / 5 + 32 : c
  return `${Math.round(v)}°${unit}`
}

export function wind(kmh: number | null | undefined, unit: Unit): string {
  if (kmh == null) return '–'
  return unit === 'F' ? `${Math.round(kmh / 1.609)} mph` : `${Math.round(kmh)} km/h`
}

export function compass(deg: number | null | undefined): string {
  if (deg == null) return ''
  return ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(deg / 45) % 8]
}

export function uvLabel(uv: number | null | undefined): string {
  if (uv == null) return '–'
  const band = uv < 3 ? 'Low' : uv < 6 ? 'Moderate' : uv < 8 ? 'High' : uv < 11 ? 'Very high' : 'Extreme'
  return `${uv.toFixed(1)} (${band})`
}

export function aqiClass(aqi: number | null | undefined): string {
  if (aqi == null) return ''
  if (aqi <= 50) return 'good'
  if (aqi <= 100) return 'moderate'
  if (aqi <= 150) return 'sensitive'
  return 'bad'
}

/** "2026-06-15T20:45" -> "20:45" (already local to the place, thanks to timezone=auto). */
export const clock = (iso: string | null | undefined) => (iso ? iso.slice(11, 16) : '–')

/** Parse YYYY-MM-DD as a *local* date (new Date('2026-06-15') would be UTC midnight). */
export function parseDay(s: string): Date {
  const [y, m, d] = s.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export const dayName = (s: string) => parseDay(s).toLocaleDateString(undefined, { weekday: 'short' })
export const shortDate = (s: string) => parseDay(s).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })

export function isoDate(d: Date): string {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)
