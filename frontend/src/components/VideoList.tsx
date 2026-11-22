import { useEffect, useState } from 'react'
import { ApiError } from '../api/client'
import type { VideosResponse } from '../api/types'
import { Spinner } from './Status'

/** Loads videos lazily; a missing YouTube key shows a friendly note, not an error. */
export default function VideoList({ load, deps }: { load: () => Promise<VideosResponse>; deps: unknown[] }) {
  const [data, setData] = useState<VideosResponse | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [playing, setPlaying] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    setLoading(true)
    setErr(null)
    setPlaying(null)
    load()
      .then((d) => alive && setData(d))
      .catch((e: ApiError) => alive && setErr(e.message))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  if (loading) return <Spinner label="Finding travel videos…" />
  if (err) return <p className="notice">🎬 {err}</p>
  if (!data?.available || !data.videos.length) return <p className="notice">🎬 {data?.message ?? 'No videos found.'}</p>

  return (
    <>
      {playing && (
        <div className="player">
          <iframe src={`https://www.youtube-nocookie.com/embed/${playing}?autoplay=1`} title="YouTube video player" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen />
        </div>
      )}
      <ul className="video-grid">
        {data.videos.map((v) => (
          <li key={v.id}>
            <button className="video" onClick={() => setPlaying(v.id)} title={`Play: ${v.title}`}>
              {v.thumbnail && <img src={v.thumbnail} alt="" loading="lazy" />}
              {/* YouTube titles arrive HTML-escaped (e.g. &#39;); decode them safely via a textarea */}
              <span className="video-title">{decodeEntities(v.title)}</span>
              <span className="muted small">{v.channel}</span>
            </button>
          </li>
        ))}
      </ul>
    </>
  )
}

function decodeEntities(s: string): string {
  const t = document.createElement('textarea')
  t.innerHTML = s
  return t.value
}
