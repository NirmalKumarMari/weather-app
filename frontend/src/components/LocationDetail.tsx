import type { VideosResponse } from '../api/types'
import MapView from './MapView'
import VideoList from './VideoList'

interface Props {
  lat: number
  lon: number
  label: string
  zoom?: number
  loadVideos: () => Promise<VideosResponse>
  videoKey: string
}

/** Map + YouTube videos side by side on desktop, stacked on phones. */
export default function LocationDetail({ lat, lon, label, zoom, loadVideos, videoKey }: Props) {
  return (
    <section className="card detail-panel" aria-label="Location details">
      <div>
        <h3>🗺️ Map</h3>
        <MapView lat={lat} lon={lon} label={label} zoom={zoom} />
      </div>
      <div>
        <h3>🎬 Travel videos</h3>
        <VideoList load={loadVideos} deps={[videoKey]} />
      </div>
    </section>
  )
}
