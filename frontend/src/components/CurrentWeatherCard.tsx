import type { CurrentWeather, Location } from '../api/types'
import { useUnit } from '../utils/units'
import { aqiClass, clock, compass, temp, uvLabel, weatherIcon, wind } from '../utils/weather'

export default function CurrentWeatherCard({ location, current }: { location: Location; current: CurrentWeather }) {
  const { unit } = useUnit()
  const aq = current.air_quality
  return (
    <section className="card current" aria-label="Current weather">
      <header className="current-head">
        <div>
          <h2>{location.name}</h2>
          <p className="muted">{location.display_name}</p>
          <p className="muted small">Local time {current.time.replace('T', ' ')} · {location.latitude.toFixed(3)}, {location.longitude.toFixed(3)}</p>
        </div>
      </header>
      <div className="current-main">
        <span className="big-icon" role="img" aria-label={current.description}>{weatherIcon(current.weather_code, current.is_day)}</span>
        <div>
          <div className="big-temp">{temp(current.temperature, unit)}</div>
          <div>{current.description}</div>
          <div className="muted small">H {temp(current.today_max, unit)} · L {temp(current.today_min, unit)}</div>
        </div>
      </div>
      <dl className="stats">
        <div><dt>🌡️ Feels like</dt><dd>{temp(current.feels_like, unit)}</dd></div>
        <div><dt>💧 Humidity</dt><dd>{current.humidity ?? '–'}%</dd></div>
        <div><dt>💨 Wind</dt><dd>{wind(current.wind_speed, unit)} {compass(current.wind_direction)}<span className="muted small"> gusts {wind(current.wind_gusts, unit)}</span></dd></div>
        <div><dt>☀️ UV index</dt><dd>{uvLabel(current.uv_index)}</dd></div>
        <div><dt>☔ Rain chance</dt><dd>{current.precipitation_probability ?? '–'}%</dd></div>
        <div>
          <dt>🫁 Air quality</dt>
          <dd>{aq?.us_aqi != null ? <span className={`aqi ${aqiClass(aq.us_aqi)}`}>{Math.round(aq.us_aqi)} · {aq.category}</span> : 'Unavailable'}</dd>
        </div>
        <div><dt>🌅 Sunrise</dt><dd>{clock(current.sunrise)}</dd></div>
        <div><dt>🌇 Sunset</dt><dd>{clock(current.sunset)}</dd></div>
      </dl>
    </section>
  )
}
