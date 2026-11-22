// Client-side checks that mirror the backend rules (backend/app/services/dates.py).
// The backend is still the source of truth; this just gives instant feedback.
import { addDays, isoDate, parseDay } from './weather'

export const MAX_RANGE_DAYS = 31
export const MAX_FORECAST_DAYS = 16
export const ARCHIVE_START = '1940-01-01'

export const maxAllowedDate = () => isoDate(addDays(new Date(), MAX_FORECAST_DAYS - 1))

export interface TripErrors {
  location?: string
  start_date?: string
  end_date?: string
  note?: string
}

export function validateTrip(v: { location: string; start_date: string; end_date: string; note?: string | null }): TripErrors {
  const e: TripErrors = {}
  if (!v.location.trim()) e.location = 'Enter a city, postal code, landmark or "lat, lon".'
  else if (v.location.length > 200) e.location = 'Location is too long.'

  if (!v.start_date) e.start_date = 'Pick a start date.'
  if (!v.end_date) e.end_date = 'Pick an end date.'
  if (v.start_date && v.end_date) {
    const start = parseDay(v.start_date)
    const end = parseDay(v.end_date)
    const days = Math.round((end.getTime() - start.getTime()) / 86_400_000) + 1
    if (start > end) e.end_date = 'End date must be on or after the start date.'
    else if (days > MAX_RANGE_DAYS) e.end_date = `Range is ${days} days; the maximum is ${MAX_RANGE_DAYS}.`
    if (v.start_date < ARCHIVE_START) e.start_date = 'Historical data starts on 1 Jan 1940.'
    if (v.end_date > maxAllowedDate()) e.end_date = `Forecasts only go ${MAX_FORECAST_DAYS} days ahead (until ${maxAllowedDate()}).`
  }
  if (v.note && v.note.length > 500) e.note = 'Notes are limited to 500 characters.'
  return e
}
