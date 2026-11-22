import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import type { Location, Overview } from '../api/types'
import CurrentWeatherCard from '../components/CurrentWeatherCard'
import ForecastGrid from '../components/ForecastGrid'
import LocationDetail from '../components/LocationDetail'
import SearchBar from '../components/SearchBar'
import { ErrorBanner, Spinner } from '../components/Status'
import TravelTips from '../components/TravelTips'

const GEO_ERRORS: Record<number, string> = {
  1: 'Location permission was denied. Allow location access in your browser, or type a place instead.',
  2: "Your device couldn't determine its location. Try again or type a place instead.",
  3: 'Getting your location timed out. Try again or type a place instead.',
}

export default function HomePage() {
  const [data, setData] = useState<Overview | null>(null)
  const [loading, setLoading] = useState(false)
  const [locating, setLocating] = useState(false)
  const [error, setError] = useState<ApiError | null>(null)
  // What to prefill on the trips page if the user clicks "Save as trip".
  const [saveQuery, setSaveQuery] = useState<string>('')
  const [lastAction, setLastAction] = useState<(() => void) | null>(null)
  const navigate = useNavigate()

  // Design decision: keep the previous result on screen when a new search fails,
  // so an error (or going offline) never blanks the page.
  const run = useCallback(async (fetcher: () => Promise<Overview>, query: string) => {
    setLoading(true)
    setError(null)
    setLastAction(() => () => run(fetcher, query))
    try {
      const d = await fetcher()
      setData(d)
      setSaveQuery(query)
    } catch (e) {
      setError(e as ApiError)
    } finally {
      setLoading(false)
      setLocating(false)
    }
  }, [])

  const search = (q: string) => run(() => api.overviewByQuery(q), q)
  const pickAlternative = (loc: Location) => run(() => api.overviewByCoords(loc.latitude, loc.longitude), `${loc.latitude.toFixed(4)}, ${loc.longitude.toFixed(4)}`)

  const useMyLocation = () => {
    if (!('geolocation' in navigator)) {
      setError(new ApiError('GEOLOCATION', "Your browser doesn't support location access. Type a place instead."))
      return
    }
    setLocating(true)
    setLoading(true)
    setError(null)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords
        run(() => api.overviewByCoords(latitude, longitude), `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`)
      },
      (err) => {
        setLocating(false)
        setLoading(false)
        setError(new ApiError('GEOLOCATION', GEO_ERRORS[err.code] ?? 'Could not get your location.'))
      },
      { enableHighAccuracy: false, timeout: 10_000, maximumAge: 5 * 60_000 },
    )
  }

  const g = data?.geocode
  const loc = data?.location

  return (
    <>
      <SearchBar onSearch={search} onUseMyLocation={useMyLocation} busy={loading} locating={locating} />
      <ErrorBanner error={error} onRetry={error?.code !== 'LOCATION_NOT_FOUND' && error?.code !== 'GEOLOCATION' ? lastAction ?? undefined : undefined} onDismiss={() => setError(null)} />
      {loading && <Spinner label={locating ? 'Finding your location…' : 'Fetching live weather…'} />}

      {!data && !loading && !error && (
        <section className="card empty">
          <h2>Where are you headed?</h2>
          <p>Search any city, zip or postal code, landmark or GPS coordinates to see live weather, a 5-day forecast, air quality and what to pack.</p>
        </section>
      )}

      {data && loc && (
        <div className={loading ? 'stale' : ''}>
          {g && (g.ambiguous || g.fuzzy) && g.alternatives.length > 0 && (
            <div className="notice did-you-mean">
              {g.fuzzy ? `Showing the closest match for "${g.query}". ` : `Several places match "${g.query}". `}
              Did you mean:{' '}
              {g.alternatives.map((a) => (
                <button key={`${a.latitude},${a.longitude}`} className="chip" onClick={() => pickAlternative(a)}>{a.display_name}</button>
              ))}
            </div>
          )}
          <div className="home-grid">
            <CurrentWeatherCard location={loc} current={data.current} />
            <TravelTips tips={data.tips} title="Traveler tips" />
          </div>
          <ForecastGrid days={data.forecast} />
          <div className="actions-row">
            <button className="btn primary" onClick={() => navigate('/trips', { state: { location: saveQuery } })}>💾 Save a trip to {loc.name}</button>
          </div>
          <LocationDetail
            lat={loc.latitude}
            lon={loc.longitude}
            label={loc.display_name}
            zoom={g?.input_type === 'landmark' || !g ? 14 : 11}
            loadVideos={() => api.videos(loc.country && !loc.name.includes(loc.country) ? `${loc.name} ${loc.country}` : loc.name)}
            videoKey={`${loc.latitude},${loc.longitude}`}
          />
        </div>
      )}
    </>
  )
}
