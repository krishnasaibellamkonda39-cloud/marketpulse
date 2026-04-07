import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { format } from 'date-fns'
import api from '../api/client'
import { ListSection, ObjectionAccordion } from '../components/BattlecardSection'
import ThreatMeter from '../components/ThreatMeter'

export default function BattlecardDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [card, setCard] = useState(null)
  const [competitor, setCompetitor] = useState(null)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)

  useEffect(() => {
    api.get(`/battlecards/${id}`)
      .then(async ({ data }) => {
        setCard(data)
        try {
          const { data: comp } = await api.get(`/competitors/${data.competitor_id}`)
          setCompetitor(comp)
        } catch {}
      })
      .catch(() => navigate('/battlecards'))
      .finally(() => setLoading(false))
  }, [id])

  const parse = (field) => {
    try { return JSON.parse(field || '[]') } catch { return [] }
  }

  const handleExport = async () => {
    setExporting(true)
    try {
      const resp = await fetch(`/api/battlecards/${id}/export`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('mp_token')}` }
      })
      if (!resp.ok) { alert('PDF export requires WeasyPrint to be installed on the server.'); return }
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `battlecard-${card.competitor_name || id}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch { alert('Export failed') }
    finally { setExporting(false) }
  }

  if (loading) return (
    <div className="flex items-center justify-center h-64 text-slate-500">
      <svg className="animate-spin w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
      </svg>Loading…
    </div>
  )

  if (!card) return null

  const strengths = parse(card.their_strengths)
  const weaknesses = parse(card.their_weaknesses)
  const advantages = parse(card.our_advantages)
  const objections = parse(card.common_objections)
  const landmines = parse(card.landmines)
  const winThemes = parse(card.win_themes)
  const proofPoints = parse(card.proof_points)

  return (
    <div className="space-y-6 fade-in max-w-5xl">
      {/* Back */}
      <button onClick={() => navigate('/battlecards')} className="btn-ghost text-xs flex items-center gap-1">
        ← Battlecards
      </button>

      {/* Header card */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
        <div className="bg-gradient-to-r from-slate-800 to-slate-900 border-b border-slate-700 px-6 py-5">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-2">
                <div className="w-12 h-12 rounded-xl bg-slate-700 flex items-center justify-center text-xl font-black text-slate-200">
                  {card.competitor_name?.[0]}
                </div>
                <div>
                  <div className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-0.5">Sales Battlecard</div>
                  <h1 className="text-2xl font-black text-slate-100">vs. {card.competitor_name}</h1>
                </div>
              </div>
              {card.positioning_statement && (
                <p className="text-sky-300 text-base font-medium italic leading-relaxed max-w-2xl">
                  "{card.positioning_statement}"
                </p>
              )}
            </div>
            <div className="flex flex-col items-center gap-1 shrink-0">
              {competitor && <ThreatMeter score={competitor.threat_score} size={72} />}
              <span className="text-xs text-slate-500">Threat</span>
            </div>
          </div>
        </div>

        {/* Action bar */}
        <div className="flex items-center gap-3 px-6 py-3 bg-slate-950/50">
          <span className="text-xs text-slate-500">
            v{card.version} · {card.signal_count} signals · Updated {format(new Date(card.last_updated), 'MMM d, yyyy')}
          </span>
          <button onClick={handleExport} disabled={exporting}
            className="btn-primary text-xs ml-auto flex items-center gap-1.5">
            {exporting
              ? <><svg className="animate-spin w-3 h-3" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>Exporting…</>
              : '⬇ Export PDF'
            }
          </button>
        </div>
      </div>

      {/* Two-column main content */}
      <div className="grid md:grid-cols-2 gap-4">
        {/* Left */}
        <div className="space-y-4">
          <div className="card p-5">
            <ListSection title="Their Strengths" items={strengths} icon="●" accentClass="text-slate-500" />
          </div>
          <div className="card p-5">
            <ListSection title="Their Weaknesses" items={weaknesses} icon="✗" accentClass="text-red-400" />
          </div>
          {card.when_we_lose && (
            <div className="card p-5 border-red-900/40">
              <h4 className="text-xs font-bold text-red-400 uppercase tracking-wider mb-2">When We Lose</h4>
              <p className="text-sm text-slate-400 italic leading-relaxed">{card.when_we_lose}</p>
            </div>
          )}
        </div>

        {/* Right */}
        <div className="space-y-4">
          <div className="card p-5 border-emerald-900/30">
            <ListSection title="Our Advantages" items={advantages} icon="✓" accentClass="text-emerald-400" />
          </div>
          <div className="card p-5">
            <ListSection title="Win Themes" items={winThemes} icon="🏆" accentClass="text-sky-400" />
          </div>
          <div className="card p-5">
            <ListSection title="Proof Points" items={proofPoints} icon="📊" accentClass="text-violet-400" />
          </div>
          {card.when_we_win && (
            <div className="card p-5 border-emerald-900/40">
              <h4 className="text-xs font-bold text-emerald-400 uppercase tracking-wider mb-2">When We Win</h4>
              <p className="text-sm text-slate-300 leading-relaxed">{card.when_we_win}</p>
            </div>
          )}
        </div>
      </div>

      {/* Common Objections */}
      {objections.length > 0 && (
        <div className="card p-5">
          <h3 className="text-sm font-bold text-slate-300 uppercase tracking-wider mb-4">
            Common Objections & Responses
          </h3>
          <ObjectionAccordion objections={objections} />
        </div>
      )}

      {/* Landmine Questions */}
      {landmines.length > 0 && (
        <div className="card p-5 border-violet-900/30">
          <h3 className="text-sm font-bold text-violet-300 uppercase tracking-wider mb-1">
            🕳️ Landmine Questions
          </h3>
          <p className="text-xs text-slate-500 mb-4">Ask these to expose their weaknesses during discovery</p>
          <ol className="space-y-3">
            {landmines.map((q, i) => (
              <li key={i} className="flex items-start gap-3">
                <span className="w-6 h-6 rounded-full bg-violet-500/20 text-violet-300 text-xs font-bold flex items-center justify-center shrink-0">
                  {i + 1}
                </span>
                <p className="text-sm text-slate-300 leading-snug">{q}</p>
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Footer */}
      <div className="text-center text-xs text-slate-600 py-2">
        Confidential — Internal Sales Use Only · MarketPulse Competitive Intelligence · v{card.version}
      </div>
    </div>
  )
}
