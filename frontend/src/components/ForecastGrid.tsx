import type { ForecastDay } from '../api/types'
import { useUnit } from '../utils/units'
import { dayName, shortDate, temp, weatherIcon, wind } from '../utils/weather'

/** 5-day forecast: a responsive CSS grid (5 across on desktop, wraps on smaller screens). */
export default function ForecastGrid({ days }: { days: ForecastDay[] }) {
  const { unit } = useUnit()
  return (
    <section className="card" aria-label="5-day forecast">
      <h3>5-day forecast</h3>
      <ol className="forecast-grid">
        {days.map((d, i) => (
          <li key={d.date} className="forecast-day">
            <div className="fd-name">{i === 0 ? 'Today' : dayName(d.date)}</div>
            <div className="muted small">{shortDate(d.date)}</div>
            <div className="fd-icon" role="img" aria-label={d.description}>{weatherIcon(d.weather_code)}</div>
            <div className="small">{d.description}</div>
            <div className="fd-temps"><strong>{temp(d.temp_max, unit)}</strong> <span className="muted">{temp(d.temp_min, unit)}</span></div>
            <div className="small">☔ {d.precipitation_probability ?? '–'}% · {d.precipitation_sum ?? 0} mm</div>
            <div className="small">💨 {wind(d.wind_speed_max, unit)} · UV {d.uv_index_max?.toFixed(0) ?? '–'}</div>
          </li>
        ))}
      </ol>
    </section>
  )
}
