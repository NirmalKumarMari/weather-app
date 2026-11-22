import type { TravelTip } from '../api/types'

const TITLES: Record<TravelTip['category'], string> = { pack: '🎒 What to pack', health: '❤️ Health', plan: '🗺️ Plan your day' }

export default function TravelTips({ tips, title = 'Travel tips' }: { tips: TravelTip[]; title?: string }) {
  if (!tips.length) return null
  const groups = (['pack', 'health', 'plan'] as const).map((c) => [c, tips.filter((t) => t.category === c)] as const).filter(([, t]) => t.length)
  return (
    <section className="card tips" aria-label={title}>
      <h3>{title}</h3>
      <div className="tips-groups">
        {groups.map(([cat, items]) => (
          <div key={cat}>
            <h4>{TITLES[cat]}</h4>
            <ul>
              {items.map((t) => (
                <li key={t.text}><span aria-hidden="true">{t.icon}</span> {t.text}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  )
}
