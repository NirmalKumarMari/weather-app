import { useState, type FormEvent } from 'react'

const EXAMPLES = ['Tokyo', 'Paris, Texas', '10001', 'SW1A 1AA', 'Eiffel Tower', '47.6, -122.3']

interface Props {
  onSearch: (q: string) => void
  onUseMyLocation: () => void
  busy: boolean
  locating: boolean
}

/** One box for every kind of location; the backend works out what was typed. */
export default function SearchBar({ onSearch, onUseMyLocation, busy, locating }: Props) {
  const [q, setQ] = useState('')
  const [err, setErr] = useState<string | null>(null)

  const submit = (e: FormEvent) => {
    e.preventDefault()
    const value = q.trim()
    if (!value) {
      setErr('Type a city, postal code, landmark or coordinates.')
      return
    }
    setErr(null)
    onSearch(value)
  }

  return (
    <section className="search card" aria-label="Search for a location">
      <form onSubmit={submit} className="search-row">
        <label htmlFor="search" className="sr-only">Location</label>
        <input
          id="search"
          type="search"
          value={q}
          maxLength={200}
          onChange={(e) => setQ(e.target.value)}
          placeholder="City, zip/postal code, landmark or 'lat, lon'"
          aria-invalid={!!err}
          aria-describedby={err ? 'search-err' : undefined}
          autoComplete="off"
        />
        <button className="btn primary" type="submit" disabled={busy}>{busy && !locating ? 'Searching…' : 'Search'}</button>
        <button className="btn" type="button" onClick={onUseMyLocation} disabled={busy}>
          📍 {locating ? 'Locating…' : 'Use my current location'}
        </button>
      </form>
      {err && <p id="search-err" className="field-error">{err}</p>}
      <p className="examples">
        Try:{' '}
        {EXAMPLES.map((ex) => (
          <button key={ex} type="button" className="chip" onClick={() => { setQ(ex); setErr(null); onSearch(ex) }} disabled={busy}>
            {ex}
          </button>
        ))}
      </p>
    </section>
  )
}
