import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { formatDistanceToNow } from 'date-fns'
import api from '../api/client'
import ThreatMeter from '../components/ThreatMeter'

export default function Battlecards() {
  const [cards, setCards] = useState([])
  const [competitors, setCompetitors] = useState([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState({})
  const navigate = useNavigate()

  useEffect(() => {
    Promise.all([api.get('/battlecards/'), api.get('/competitors/')])
      .then(([bc, comp]) => {
        setCards(bc.data)
        setCompetitors(comp.data)
      })
      .finally(() => setLoading(false))
  }, [])

  const handleGenerate = async (competitorId, e) => {
    e.stopPropagation()
    setGenerating(g => ({ ...g, [competitorId]: true }))
    try {
      const { data } = await api.post(`/battlecards/generate/${competitorId}`)
      setCards(prev => {
        const exists = prev.find(c => c.competitor_id === competitorId)
        return exists ? prev.map(c => c.competitor_id === competitorId ? data : c) : [...prev, data]
      })
    } catch {}
    finally { setGenerating(g => ({ ...g, [competitorId]: false })) }
  }

  const handleExport = async (cardId, e) => {
    e.stopPropagation()
    try {
      const resp = await fetch(`/api/battlecards/${cardId}/export`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('mp_token')}` }
      })
      if (!resp.ok) { alert('PDF export failed — WeasyPrint may not be installed.'); return }
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = 'battlecard.pdf'; a.click()
      URL.revokeObjectURL(url)
    } catch { alert('Export failed') }
  }

  // Competitors with no battlecard
  const coveredIds = new Set(cards.map(c => c.competitor_id))
  const uncoveredCompetitors = competitors.filter(c => !coveredIds.has(c.id))

  if (loading) return (
    <div className="flex items-center justify-center h-64 text-slate-500">
      <svg className="animate-spin w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
      </svg>
      Loading…
    </div>
  )

  return (
    <div className="space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Sales Battlecards</h1>
        <p className="text-slate-500 text-sm mt-0.5">AI-generated competitive positioning for your sales team</p>
      </div>

      {/* Existing battlecards */}
      {cards.length > 0 && (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
          {cards.map(card => {
            const comp = competitors.find(c => c.id === card.competitor_id)
            const advantages = JSON.parse(card.our_advantages || '[]')
            const isGen = generating[card.competitor_id]
            return (
              <div key={card.id}
                className="card-hover p-5 flex flex-col gap-4 group"
                onClick={() => navigate(`/battlecards/${card.id}`)}>
                {/* Header */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-slate-800 flex items-center justify-center font-bold text-slate-300">
                      {card.competitor_name?.[0] || '?'}
                    </div>
                    <div>
                      <h3 className="font-bold text-slate-100">{card.competitor_name || 'Unknown'}</h3>
                      <p className="text-xs text-slate-500">v{card.version} · {card.signal_count} signals</p>
                    </div>
                  </div>
                  {comp && <ThreatMeter score={comp.threat_score} size={44} />}
                </div>

                {/* Positioning */}
                {card.positioning_statement && (
                  <p className="text-xs text-sky-300/80 italic leading-relaxed line-clamp-2">
                    "{card.positioning_statement}"
                  </p>
                )}

                {/* Advantages preview */}
                {advantages.length > 0 && (
                  <div>
                    <p className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1.5">Our Advantages</p>
                    <ul className="space-y-1">
                      {advantages.slice(0, 2).map((a, i) => (
                        <li key={i} className="text-xs text-slate-400 flex items-start gap-1.5">
                          <span className="text-emerald-400 shrink-0 mt-0.5">✓</span>
                          <span className="line-clamp-1">{a}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Updated */}
                <p className="text-xs text-slate-600 mt-auto">
                  Updated {formatDistanceToNow(new Date(card.last_updated), { addSuffix: true })}
                </p>

                {/* Actions */}
                <div className="flex gap-2 pt-2 border-t border-slate-800">
                  <button
                    onClick={e => handleGenerate(card.competitor_id, e)}
                    disabled={isGen}
                    className="btn-ghost text-xs py-1 flex items-center gap-1"
                  >
                    {isGen ? <svg className="animate-spin w-3 h-3" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> : '↻'}
                    {isGen ? 'Regenerating…' : 'Regenerate'}
                  </button>
                  <button onClick={e => { e.stopPropagation(); navigate(`/battlecards/${card.id}`) }} className="btn-ghost text-xs py-1">View →</button>
                  <button onClick={e => handleExport(card.id, e)} className="btn-ghost text-xs py-1 ml-auto">⬇ PDF</button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Uncovered competitors */}
      {uncoveredCompetitors.length > 0 && (
        <div>
          <h2 className="section-title text-sm text-slate-500">Generate Battlecards</h2>
          <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-3">
            {uncoveredCompetitors.map(comp => (
              <div key={comp.id} className="card p-4 border-dashed opacity-70 hover:opacity-100 transition-opacity">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-xl bg-slate-800 flex items-center justify-center font-bold text-slate-400">
                    {comp.name[0]}
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-300 text-sm">{comp.name}</h3>
                    <p className="text-xs text-slate-600">{comp.signal_count_7d || 0} signals this week</p>
                  </div>
                </div>
                <button
                  onClick={() => handleGenerate(comp.id, { stopPropagation: () => {} })}
                  disabled={generating[comp.id]}
                  className="btn-primary w-full text-xs flex items-center justify-center gap-2"
                >
                  {generating[comp.id]
                    ? <><svg className="animate-spin w-3 h-3" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>Generating…</>
                    : '✨ Generate Battlecard'
                  }
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {cards.length === 0 && competitors.length === 0 && (
        <div className="card p-12 text-center">
          <p className="text-slate-500 text-sm">Add competitors first, then generate battlecards.</p>
        </div>
      )}
    </div>
  )
}
