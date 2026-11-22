// Types mirror the backend's Pydantic schemas (backend/app/schemas.py).

export interface Location {
  name: string
  display_name: string
  latitude: number
  longitude: number
  country?: string | null
  country_code?: string | null
  admin1?: string | null
  timezone?: string | null
  source: 'open-meteo' | 'nominatim' | 'coordinates'
}

export interface GeocodeResult {
  query: string
  input_type: 'city' | 'postal_code' | 'coordinates' | 'landmark'
  best: Location
  alternatives: Location[]
  ambiguous: boolean
  fuzzy: boolean
}

export interface AirQuality {
  us_aqi: number | null
  category: string | null
  pm2_5: number | null
  pm10: number | null
}

export interface CurrentWeather {
  time: string
  temperature: number | null
  feels_like: number | null
  humidity: number | null
  precipitation: number | null
  weather_code: number | null
  description: string
  is_day: boolean
  cloud_cover: number | null
  wind_speed: number | null
  wind_gusts: number | null
  wind_direction: number | null
  uv_index: number | null
  today_max: number | null
  today_min: number | null
  precipitation_probability: number | null
  sunrise: string | null
  sunset: string | null
  air_quality: AirQuality | null
}

export interface ForecastDay {
  date: string
  weather_code: number | null
  description: string
  temp_max: number | null
  temp_min: number | null
  precipitation_sum: number | null
  precipitation_probability: number | null
  wind_speed_max: number | null
  uv_index_max: number | null
  sunrise: string | null
  sunset: string | null
}

export interface TravelTip {
  icon: string
  category: 'pack' | 'health' | 'plan'
  text: string
}

export interface Overview {
  location: Location
  geocode: GeocodeResult | null
  current: CurrentWeather
  forecast: ForecastDay[]
  tips: TravelTip[]
}

export interface RecordSummary {
  days: number
  avg_max: number | null
  avg_min: number | null
  highest: number | null
  lowest: number | null
  total_precipitation: number | null
  rainy_days: number
}

export interface WeatherRecord {
  id: number
  query: string
  input_type: string
  location_name: string
  display_name: string
  latitude: number
  longitude: number
  country: string | null
  timezone: string | null
  start_date: string
  end_date: string
  note: string | null
  created_at: string
  updated_at: string
  summary: RecordSummary | null
}

export interface DailyRow {
  date: string
  temp_max: number | null
  temp_min: number | null
  precipitation_sum: number | null
  weather_code: number | null
  description: string | null
}

export interface RecordDetail extends WeatherRecord {
  daily: DailyRow[]
  tips: TravelTip[]
}

export interface RecordInput {
  location: string
  start_date: string
  end_date: string
  note?: string | null
}

export interface Video {
  id: string
  title: string
  channel: string
  thumbnail: string | null
  url: string
  published_at: string | null
}

export interface VideosResponse {
  available: boolean
  message: string | null
  query: string
  videos: Video[]
}

export type ExportFormat = 'json' | 'csv' | 'xml' | 'md' | 'pdf'
