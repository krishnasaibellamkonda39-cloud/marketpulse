import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { formatDistanceToNow, format } from 'date-fns'
import api from '../api/client'
import ThreatMeter from '../components/ThreatMeter'
import SignalCard from '../components/SignalCard'
import SignalTypeBadge, { ImpactBadge } from '../components/SignalTypeBadge'

const TARGET_TYPE_ICON = {
  homepage: '🏠', pricing: '💰', jobs: '👥', blog: '📝',
  changelog: '📋', reviews: '⭐', other: '🔗'
}

const CATEGORY_COLOR = {
  direct: 'text-red-300 bg-red-500/10 border-red-500/20',
  indirect: 'text-amber-300 bg-amber-500/10 border-amber-500/20',
  emerging: 'text-blue-300 bg-blue-500/10 border-blue-500/20',
}

export default function CompetitorDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [competitor, setCompetitor] = useState(null)
  const [signals, setSignals] = useState([])
  const [battlecard, setBattlecard] = useState(null)
  const [scanning, setScanning] = useState(false)
  const [scanMsg, setScanMsg] = useState('')
  const [loading, setLoading] = useState(true)
  const [addTargetForm, setAddTargetForm] = useState({ show: false, url: '', target_type: 'blog' })
  const [generatingBC, setGeneratingBC] = useState(false)

  useEffect(() => {
    const fetchAll = async () => {
      setLoading(true)
      try {
        const [compRes, sigRes] = await Promise.all([
          api.get(`/competitors/${id}`),
          api.get(`/signals/?competitor_id=${id}&limit=50`),
        ])
        setCompetitor(compRes.data)
        setSignals(sigRes.data)

        // Load battlecard
        try {
          const { data: cards } = await api.get('/battlecards/')
          const card = cards.find(c => c.competitor_id === parseInt(id))
          if (card) setBattlecard(card)
        } catch {}
      } catch { navigate('/') }
      finally { setLoading(false) }
    }
    fetchAll()
  }, [id])

  const handleScan = async () => {
    setScanning(true)
    setScanMsg('Scan triggered — results will appear shortly…')
    try {
      await api.post(`/competitors/${id}/scan`)
      setTimeout(async () => {
        const { data } = await api.get(`/signals/?competitor_id=${id}&limit=50`)
        setSignals(data)
        setScanMsg('Scan complete.')
        setScanning(false)
      }, 4000)
    } catch {
      setScanMsg('Scan failed.')
      setScanning(false)
    }
  }

  const handleToggleTarget = async (target) => {
    await api.patch(`/competitors/targets/${target.id}`, { is_active: !target.is_active })
    setCompetitor(prev => ({
      ...prev,
      monitor_targets: prev.monitor_targets.map(t =>
        t.id === target.id ? { ...t, is_active: !t.is_active } : t
      )
    }))
  }

  const handleAddTarget = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/competitors/${id}/targets`, {
        competitor_id: parseInt(id),
        target_type: addTargetForm.target_type,
        url: addTargetForm.url,
        check_frequency_hours: 24
      })
      const { data } = await api.get(`/competitors/${id}`)
      setCompetitor(data)
      setAddTargetForm({ show: false, url: '', target_type: 'blog' })
    } catch {}
  }

  const handleDismiss = async (sigId) => {
    await api.patch(`/signals/${sigId}/dismiss`)
    setSignals(prev => prev.map(s => s.id === sigId ? { ...s, is_dismissed: true } : s))
  }

  const handleGenerateBC = async () => {
    setGeneratingBC(true)
    try {
      const { data } = await api.post(`/battlecards/generate/${id}`)
      setBattlecard(data)
    } catch {}
    finally { setGeneratingBC(false) }
  }

  if (loading) return (
    <div className="flex items-center justify-center h-64 text-slate-500">
      <svg className="animate-spin w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
      </svg>
      Loading…
    </div>
  )

  if (!competitor) return null

  return (
    <div className="space-y-6 fade-in">
      {/* Back */}
      <button onClick={() => navigate('/')} className="btn-ghost text-xs flex items-center gap-1">
        ← Dashboard
      </button>

      {/* Header */}
      <div className="card p-6">
        <div className="flex items-start gap-4">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-slate-700 to-slate-800 flex items-center justify-center text-2xl font-bold text-slate-300 shrink-0">
            {competitor.name[0]}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-2xl font-bold text-slate-100">{competitor.name}</h1>
              <span className={`badge border text-xs px-2 py-0.5 ${CATEGORY_COLOR[competitor.category] || CATEGORY_COLOR.emerging}`}>
                {competitor.category}
              </span>
            </div>
            <div className="flex flex-wrap gap-3 mt-1 text-sm text-slate-500">
              {competitor.website_url && (
                <a href={competitor.website_url} target="_blank" rel="noopener noreferrer"
                  className="text-sky-400 hover:text-sky-300 transition-colors">
                  {competitor.website_url} ↗
                </a>
              )}
              {competitor.hq_location && <span>📍 {competitor.hq_location}</span>}
              {competitor.employee_count_estimate && <span>👥 ~{competitor.employee_count_estimate} employees</span>}
              <span>Added {format(new Date(competitor.first_added), 'MMM d, yyyy')}</span>
            </div>
            {competitor.description && (
              <p className="text-slate-400 text-sm mt-2 leading-relaxed">{competitor.description}</p>
            )}
          </div>
          <div className="shrink-0 flex flex-col items-center gap-2">
            <ThreatMeter score={competitor.threat_score} size={72} />
            <span className="text-xs text-slate-500">Threat Score</span>
          </div>
        </div>

        {/* Scan controls */}
        <div className="flex items-center gap-3 mt-4 pt-4 border-t border-slate-800">
          <button onClick={handleScan} disabled={scanning} className="btn-primary flex items-center gap-2">
            {scanning && <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>}
            {scanning ? 'Scanning…' : '🔍 Scan Now'}
          </button>
          {scanMsg && <span className="text-xs text-slate-400">{scanMsg}</span>}
          {competitor.last_activity && (
            <span className="text-xs text-slate-500 ml-auto">
              Last activity {formatDistanceToNow(new Date(competitor.last_activity), { addSuffix: true })}
            </span>
          )}
        </div>
      </div>

      {/* Monitor targets */}
      <div className="card p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-slate-300 uppercase tracking-wider">Monitor Targets</h2>
          <button onClick={() => setAddTargetForm(f => ({ ...f, show: !f.show }))} className="btn-ghost text-xs">
            + Add URL
          </button>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {competitor.monitor_targets?.map(t => (
            <div key={t.id} className={`p-3 rounded-lg border text-xs transition-colors ${
              t.is_active ? 'border-slate-700 bg-slate-800/50' : 'border-slate-800 bg-slate-900/50 opacity-60'
            }`}>
              <div className="flex items-center justify-between mb-1">
                <span className="font-semibold text-slate-300">
                  {TARGET_TYPE_ICON[t.target_type] || '🔗'} {t.target_type}
                </span>
                <button onClick={() => handleToggleTarget(t)}
                  className={`text-[10px] px-1.5 py-0.5 rounded font-semibold transition-colors ${
                    t.is_active ? 'bg-green-500/20 text-green-400 hover:bg-red-500/20 hover:text-red-400'
                                : 'bg-slate-700 text-slate-500 hover:bg-green-500/20 hover:text-green-400'
                  }`}>
                  {t.is_active ? 'Active' : 'Paused'}
                </button>
              </div>
              <p className="text-slate-500 truncate" title={t.url}>{t.url}</p>
              {t.last_checked && (
                <p className="text-slate-600 mt-1">
                  Checked {formatDistanceToNow(new Date(t.last_checked), { addSuffix: true })}
                </p>
              )}
              {t.last_changed && (
                <p className="text-teal-500 mt-0.5">
                  Changed {formatDistanceToNow(new Date(t.last_changed), { addSuffix: true })}
                </p>
              )}
              {t.error_message && (
                <p className="text-red-400 mt-0.5 truncate" title={t.error_message}>⚠ {t.error_message}</p>
              )}
            </div>
          ))}
        </div>

        {addTargetForm.show && (
          <form onSubmit={handleAddTarget} className="mt-3 pt-3 border-t border-slate-800 flex items-end gap-2 flex-wrap">
            <div>
              <label className="label text-[10px]">Type</label>
              <select className="input text-xs py-1.5" value={addTargetForm.target_type}
                onChange={e => setAddTargetForm(f => ({ ...f, target_type: e.target.value }))}>
                {['homepage','pricing','jobs','blog','changelog','reviews','other'].map(t => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
            <div className="flex-1 min-w-[200px]">
              <label className="label text-[10px]">URL</label>
              <input className="input text-xs py-1.5" placeholder="https://…" value={addTargetForm.url}
                onChange={e => setAddTargetForm(f => ({ ...f, url: e.target.value }))} required type="url" />
            </div>
            <button type="submit" className="btn-primary text-xs py-1.5">Add</button>
            <button type="button" onClick={() => setAddTargetForm(f => ({ ...f, show: false }))} className="btn-secondary text-xs py-1.5">Cancel</button>
          </form>
        )}
      </div>

      {/* Signals */}
      <div>
        <h2 className="section-title flex items-center gap-2">
          Signal Timeline
          <span className="text-xs font-normal text-slate-500">({signals.length} total)</span>
        </h2>
        <div className="space-y-3">
          {signals.length === 0 ? (
            <div className="card p-8 text-center text-slate-500 text-sm">
              No signals yet — click "Scan Now" to fetch the latest intelligence.
            </div>
          ) : signals.map(s => (
            <SignalCard key={s.id} signal={s} onDismiss={handleDismiss} />
          ))}
        </div>
      </div>

      {/* Battlecard panel */}
      <div className="card p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="section-title mb-0">Sales Battlecard</h2>
          <div className="flex gap-2">
            {battlecard && (
              <button onClick={() => navigate(`/battlecards/${battlecard.id}`)} className="btn-secondary text-xs">
                View Full →
              </button>
            )}
            <button onClick={handleGenerateBC} disabled={generatingBC} className="btn-primary text-xs flex items-center gap-1">
              {generatingBC && <svg className="animate-spin w-3 h-3" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>}
              {generatingBC ? 'Generating…' : battlecard ? '↻ Regenerate' : '✨ Generate Battlecard'}
            </button>
          </div>
        </div>

        {battlecard ? (
          <div>
            <p className="text-sky-300 font-medium text-sm mb-3 italic">"{battlecard.positioning_statement}"</p>
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <p className="text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-2">Our Advantages</p>
                <ul className="space-y-1">
                  {JSON.parse(battlecard.our_advantages || '[]').slice(0, 3).map((a, i) => (
                    <li key={i} className="text-xs text-slate-300 flex items-start gap-1.5">
                      <span className="text-emerald-400 mt-0.5">✓</span>{a}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <p className="text-xs font-semibold text-red-400 uppercase tracking-wider mb-2">Their Weaknesses</p>
                <ul className="space-y-1">
                  {JSON.parse(battlecard.their_weaknesses || '[]').slice(0, 3).map((w, i) => (
                    <li key={i} className="text-xs text-slate-300 flex items-start gap-1.5">
                      <span className="text-red-400 mt-0.5">✗</span>{w}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
            <p className="text-xs text-slate-600 mt-3">
              v{battlecard.version} · {battlecard.signal_count} signals · Updated {formatDistanceToNow(new Date(battlecard.last_updated), { addSuffix: true })}
            </p>
          </div>
        ) : (
          <p className="text-slate-500 text-sm">
            No battlecard yet. Generate one using AI analysis of all collected signals.
          </p>
        )}
      </div>
    </div>
  )
}
