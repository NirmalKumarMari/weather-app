import 'leaflet/dist/leaflet.css'
import { CircleMarker, MapContainer, Popup, TileLayer } from 'react-leaflet'

interface Props {
  lat: number
  lon: number
  label: string
  zoom?: number
}

/** Leaflet + OpenStreetMap tiles: no API key required.
 *  A CircleMarker avoids Leaflet's default PNG marker, whose image paths break under bundlers. */
export default function MapView({ lat, lon, label, zoom = 11 }: Props) {
  return (
    <div className="map-wrap">
      {/* key forces a fresh map when the location changes, so it re-centers */}
      <MapContainer key={`${lat},${lon}`} center={[lat, lon]} zoom={zoom} scrollWheelZoom={false} className="map">
        <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        <CircleMarker center={[lat, lon]} radius={10} pathOptions={{ color: '#1d4ed8', fillColor: '#3b82f6', fillOpacity: 0.6 }}>
          <Popup>{label}</Popup>
        </CircleMarker>
      </MapContainer>
      <p className="small map-links">
        <a href={`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=${zoom}/${lat}/${lon}`} target="_blank" rel="noreferrer">Open in OpenStreetMap</a>
        {' · '}
        <a href={`https://www.google.com/maps/search/?api=1&query=${lat},${lon}`} target="_blank" rel="noreferrer">Open in Google Maps</a>
      </p>
    </div>
  )
}
