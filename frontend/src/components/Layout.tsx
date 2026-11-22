import { NavLink, Outlet } from 'react-router-dom'
import { useOnlineStatus } from '../hooks/useOnlineStatus'
import { useUnit } from '../utils/units'
import { OfflineBanner } from './Status'

export default function Layout() {
  const online = useOnlineStatus()
  const { unit, toggle } = useUnit()
  return (
    <div className="app">
      <header className="topbar">
        <NavLink to="/" className="brand">⛅ Traveler's Weather</NavLink>
        <nav aria-label="Main">
          <NavLink to="/" end>Weather</NavLink>
          <NavLink to="/trips">Saved trips</NavLink>
          <NavLink to="/about">About</NavLink>
        </nav>
        <button className="btn small unit-toggle" onClick={toggle} aria-label={`Switch to °${unit === 'C' ? 'F' : 'C'}`}>
          °{unit} ⇄ °{unit === 'C' ? 'F' : 'C'}
        </button>
      </header>
      {!online && <OfflineBanner />}
      <main className="container">
        <Outlet />
      </main>
      <footer className="footer">
        <p>
          Built by <strong>Nirmal Kumar Marimuthu</strong> for the PM Accelerator AI Engineer Intern technical assessment.{' '}
          <NavLink to="/about">About PM Accelerator</NavLink>
        </p>
        <p className="muted small">Weather &amp; geocoding: Open-Meteo · Geocoding fallback &amp; maps: © OpenStreetMap contributors · Videos: YouTube</p>
      </footer>
    </div>
  )
}
