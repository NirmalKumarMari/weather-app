import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { useLocation } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import type { ExportFormat, RecordDetail, RecordInput, WeatherRecord } from '../api/types'
import LocationDetail from '../components/LocationDetail'
import { ErrorBanner, Spinner } from '../components/Status'
import TravelTips from '../components/TravelTips'
import { useUnit } from '../utils/units'
import { ARCHIVE_START, maxAllowedDate, validateTrip, type TripErrors } from '../utils/validation'
import { addDays, isoDate, shortDate, temp, weatherIcon } from '../utils/weather'

const FORMATS: { id: ExportFormat; label: string }[] = [
  { id: 'json', label: 'JSON' },
  { id: 'csv', label: 'CSV' },
  { id: 'xml', label: 'XML' },
  { id: 'md', label: 'Markdown' },
  { id: 'pdf', label: 'PDF' },
]

// ---------------- Create / edit form ----------------
function TripForm({ initial, submitLabel, onSubmit, onCancel }: { initial: RecordInput; submitLabel: string; onSubmit: (v: RecordInput) => Promise<void>; onCancel?: () => void }) {
  const [v, setV] = useState<RecordInput>(initial)
  const [errors, setErrors] = useState<TripErrors>({})
  const [serverError, setServerError] = useState<ApiError | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => setV(initial), [initial])

  const set = (k: keyof RecordInput) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setV({ ...v, [k]: e.target.value })
    setErrors({ ...errors, [k]: undefined })
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    // Client-side validation first, for instant feedback...
    const errs = validateTrip(v)
    setErrors(errs)
    if (Object.keys(errs).length) return
    // ...then the server validates again (location must exist, dates re-checked).
    setSaving(true)
    setServerError(null)
    try {
      await onSubmit({ ...v, location: v.location.trim(), note: v.note?.trim() || null })
    } catch (err) {
      const apiErr = err as ApiError
      if (apiErr.code === 'LOCATION_NOT_FOUND') setErrors({ location: apiErr.message })
      else if (apiErr.code === 'INVALID_DATE_RANGE') setErrors({ end_date: apiErr.message })
      else setServerError(apiErr)
    } finally {
      setSaving(false)
    }
  }

  const field = (k: keyof TripErrors) => ({ 'aria-invalid': !!errors[k], 'aria-describedby': errors[k] ? `${k}-err` : undefined })

  return (
    <form className="trip-form" onSubmit={submit} noValidate>
      <div className="form-grid">
        <label className="span-2">
          Location
          <input value={v.location} onChange={set('location')} placeholder="City, zip/postal code, landmark or 'lat, lon'" maxLength={200} {...field('location')} />
          {errors.location && <span id="location-err" className="field-error">{errors.location}</span>}
        </label>
        <label>
          Start date
          <input type="date" value={v.start_date} min={ARCHIVE_START} max={maxAllowedDate()} onChange={set('start_date')} {...field('start_date')} />
          {errors.start_date && <span id="start_date-err" className="field-error">{errors.start_date}</span>}
        </label>
        <label>
          End date
          <input type="date" value={v.end_date} min={v.start_date || ARCHIVE_START} max={maxAllowedDate()} onChange={set('end_date')} {...field('end_date')} />
          {errors.end_date && <span id="end_date-err" className="field-error">{errors.end_date}</span>}
        </label>
        <label className="span-2">
          Note <span className="muted small">(optional)</span>
          <textarea value={v.note ?? ''} onChange={set('note')} maxLength={500} rows={2} placeholder="e.g. Conference trip, pack formal shoes" {...field('note')} />
          {errors.note && <span id="note-err" className="field-error">{errors.note}</span>}
        </label>
      </div>
      <p className="muted small">Up to 31 days, from 1940 up to 16 days ahead. Past dates use the historical archive; future dates use the forecast.</p>
      <ErrorBanner error={serverError} onDismiss={() => setServerError(null)} />
      <div className="actions-row">
        <button className="btn primary" type="submit" disabled={saving}>{saving ? 'Fetching weather…' : submitLabel}</button>
        {onCancel && <button className="btn" type="button" onClick={onCancel} disabled={saving}>Cancel</button>}
      </div>
    </form>
  )
}

// ---------------- Export links ----------------
function ExportLinks({ id }: { id?: number }) {
  return (
    <span className="export-links">
      {FORMATS.map((f) => (
        <a key={f.id} className="btn small" href={id ? api.exportOneUrl(id, f.id) : api.exportAllUrl(f.id)} download>
          {f.label}
        </a>
      ))}
    </span>
  )
}

// ---------------- Record detail ----------------
function RecordView({ record, onEdit, onClose }: { record: RecordDetail; onEdit: () => void; onClose: () => void }) {
  const { unit } = useUnit()
  const s = record.summary
  return (
    <section className="card record-detail" aria-label={`Trip ${record.id} details`}>
      <header className="record-head">
        <div>
          <h2>#{record.id} · {record.location_name}</h2>
          <p className="muted">{record.display_name}</p>
          <p className="small">📅 {record.start_date} → {record.end_date} · searched as “{record.query}” ({record.input_type.replace('_', ' ')})</p>
          {record.note && <p className="note">📝 {record.note}</p>}
        </div>
        <div className="actions-row">
          <button className="btn" onClick={onEdit}>✏️ Edit</button>
          <button className="btn ghost" onClick={onClose} aria-label="Close details">✕</button>
        </div>
      </header>
      {s && (
        <dl className="stats">
          <div><dt>Avg high</dt><dd>{temp(s.avg_max, unit)}</dd></div>
          <div><dt>Avg low</dt><dd>{temp(s.avg_min, unit)}</dd></div>
          <div><dt>Hottest</dt><dd>{temp(s.highest, unit)}</dd></div>
          <div><dt>Coldest</dt><dd>{temp(s.lowest, unit)}</dd></div>
          <div><dt>Total rain</dt><dd>{s.total_precipitation ?? '–'} mm</dd></div>
          <div><dt>Rainy days</dt><dd>{s.rainy_days} / {s.days}</dd></div>
        </dl>
      )}
      <p className="small">Export this trip: <ExportLinks id={record.id} /></p>
      <div className="table-scroll">
        <table className="daily-table">
          <thead>
            <tr><th>Date</th><th></th><th>Conditions</th><th>Max</th><th>Min</th><th>Precip</th></tr>
          </thead>
          <tbody>
            {record.daily.map((d) => (
              <tr key={d.date}>
                <td>{shortDate(d.date)}</td>
                <td aria-hidden="true">{weatherIcon(d.weather_code)}</td>
                <td>{d.description ?? '–'}</td>
                <td>{temp(d.temp_max, unit)}</td>
                <td>{temp(d.temp_min, unit)}</td>
                <td>{d.precipitation_sum ?? '–'} mm</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <TravelTips tips={record.tips} title="Packing list for this trip" />
      <LocationDetail
        lat={record.latitude}
        lon={record.longitude}
        label={record.display_name}
        zoom={record.input_type === 'landmark' || record.input_type === 'coordinates' ? 15 : 11}
        loadVideos={() => api.recordVideos(record.id)}
        videoKey={`${record.id}-${record.updated_at}`}
      />
    </section>
  )
}

// ---------------- Page ----------------
export default function TripsPage() {
  const routeState = useLocation().state as { location?: string } | null
  const today = new Date()
  const [createInitial] = useState<RecordInput>(() => ({
    location: routeState?.location ?? '',
    start_date: isoDate(today),
    end_date: isoDate(addDays(today, 4)),
    note: '',
  }))
  const [records, setRecords] = useState<WeatherRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<ApiError | null>(null)
  const [filter, setFilter] = useState('')
  const [selected, setSelected] = useState<RecordDetail | null>(null)
  const [editing, setEditing] = useState(false)
  const [flash, setFlash] = useState<string | null>(null)
  const [formKey, setFormKey] = useState(0)

  const refresh = useCallback(async (q?: string) => {
    setLoading(true)
    try {
      setRecords(await api.listRecords(q))
      setError(null)
    } catch (e) {
      setError(e as ApiError)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(() => refresh(filter.trim() || undefined), 250) // debounce the filter box
    return () => clearTimeout(t)
  }, [filter, refresh])

  const say = (msg: string) => {
    setFlash(msg)
    setTimeout(() => setFlash(null), 4000)
  }

  const create = async (v: RecordInput) => {
    const rec = await api.createRecord(v)
    say(`Saved trip #${rec.id} to ${rec.location_name} with ${rec.daily.length} days of weather.`)
    setSelected(rec)
    setEditing(false)
    setFormKey((k) => k + 1) // reset the form
    refresh(filter.trim() || undefined)
  }

  const update = async (v: RecordInput) => {
    if (!selected) return
    const rec = await api.updateRecord(selected.id, v)
    say(`Updated trip #${rec.id}. Weather re-fetched if the location or dates changed.`)
    setSelected(rec)
    setEditing(false)
    refresh(filter.trim() || undefined)
  }

  const view = async (id: number, edit = false) => {
    try {
      setSelected(await api.getRecord(id))
      setEditing(edit)
      setError(null)
      requestAnimationFrame(() => document.getElementById('record-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
    } catch (e) {
      setError(e as ApiError)
    }
  }

  const remove = async (r: WeatherRecord) => {
    if (!window.confirm(`Delete trip #${r.id} (${r.location_name})? This cannot be undone.`)) return
    try {
      await api.deleteRecord(r.id)
      if (selected?.id === r.id) setSelected(null)
      say(`Deleted trip #${r.id}.`)
      refresh(filter.trim() || undefined)
    } catch (e) {
      setError(e as ApiError)
    }
  }

  return (
    <>
      <section className="card">
        <h2>Plan a trip</h2>
        <p className="muted">Save a location and date range. We'll store the daily highs, lows and rain for every day.</p>
        <TripForm key={formKey} initial={createInitial} submitLabel="Save trip" onSubmit={create} />
      </section>

      {flash && <div className="flash" role="status">✅ {flash}</div>}
      <ErrorBanner error={error} onRetry={() => refresh(filter.trim() || undefined)} onDismiss={() => setError(null)} />

      <div id="record-panel">
        {selected && editing && (
          <section className="card">
            <h2>Edit trip #{selected.id}</h2>
            <p className="muted small">Temperatures can't be edited by hand. Change the location or dates and we'll fetch fresh weather.</p>
            <TripForm
              initial={{ location: selected.query, start_date: selected.start_date, end_date: selected.end_date, note: selected.note ?? '' }}
              submitLabel="Save changes"
              onSubmit={update}
              onCancel={() => setEditing(false)}
            />
          </section>
        )}
        {selected && !editing && <RecordView record={selected} onEdit={() => setEditing(true)} onClose={() => setSelected(null)} />}
      </div>

      <section className="card">
        <div className="table-head">
          <h2>Saved trips <span className="muted">({records.length})</span></h2>
          <input type="search" placeholder="Filter by location…" value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter saved trips" />
        </div>
        <p className="small">Export all: <ExportLinks /></p>
        {loading && !records.length ? (
          <Spinner label="Loading saved trips…" />
        ) : records.length === 0 ? (
          <p className="notice">{filter ? 'No trips match that filter.' : 'No saved trips yet. Use the form above to create one.'}</p>
        ) : (
          <table className="records-table">
            <thead>
              <tr><th>#</th><th>Location</th><th>Dates</th><th>Avg high / low</th><th>Rainy days</th><th>Note</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <RecordRow key={r.id} r={r} onView={() => view(r.id)} onEdit={() => view(r.id, true)} onDelete={() => remove(r)} active={selected?.id === r.id} />
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  )
}

function RecordRow({ r, onView, onEdit, onDelete, active }: { r: WeatherRecord; onView: () => void; onEdit: () => void; onDelete: () => void; active: boolean }) {
  const { unit } = useUnit()
  const [fmt, setFmt] = useState<ExportFormat>('json')
  // data-label lets the CSS turn each row into a labelled card on phones.
  return (
    <tr className={active ? 'active' : ''}>
      <td data-label="#">{r.id}</td>
      <td data-label="Location"><strong>{r.location_name}</strong><div className="muted small">{r.country ?? r.display_name}</div></td>
      <td data-label="Dates">{r.start_date} → {r.end_date}</td>
      <td data-label="Avg high / low">{temp(r.summary?.avg_max, unit)} / {temp(r.summary?.avg_min, unit)}</td>
      <td data-label="Rainy days">{r.summary ? `${r.summary.rainy_days} / ${r.summary.days}` : '–'}</td>
      <td data-label="Note" className="note-cell">{r.note ?? <span className="muted">–</span>}</td>
      <td data-label="Actions">
        <div className="row-actions">
          <button className="btn small" onClick={onView}>View</button>
          <button className="btn small" onClick={onEdit}>Edit</button>
          <button className="btn small danger" onClick={onDelete}>Delete</button>
          <span className="export-one">
            <select value={fmt} onChange={(e) => setFmt(e.target.value as ExportFormat)} aria-label={`Export format for trip ${r.id}`}>
              {FORMATS.map((f) => <option key={f.id} value={f.id}>{f.label}</option>)}
            </select>
            <a className="btn small" href={api.exportOneUrl(r.id, fmt)} download>Export</a>
          </span>
        </div>
      </td>
    </tr>
  )
}
