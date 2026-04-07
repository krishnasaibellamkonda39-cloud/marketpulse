import { useState, useEffect, useCallback, useRef } from 'react'
import { format, isToday, isYesterday, isThisWeek } from 'date-fns'
import api from '../api/client'
import SignalCard from '../components/SignalCard'

const SIGNAL_TYPES = ['pricing_change','hiring_signal','review_trend','product_launch',
  'new_feature','messaging_shift','leadership_change','funding','other']
const IMPACT_LEVELS = ['critical','high','medium','low']

function groupByDate(signals) {
  const groups = { Today: [], Yesterday: [], 'This Week': [], Earlier: [] }
  signals.forEach(s => {
    const d = new Date(s.detected_at)
    if (isToday(d)) groups.Today.push(s)
    else if (isYesterday(d)) groups.Yesterday.push(s)
    else if (isThisWeek(d)) groups['This Week'].push(s)
    else groups.Earlier.push(s)
  })
  return groups
}

export default function SignalFeed() {
  const [signals, setSignals] = useState([])
  const [competitors, setCompetitors] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({
    competitor_id: '', signal_type: '', impact_level: '', show_dismissed: false
  })
  const [selected, setSelected] = useState(new Set())
  const latestId = useRef(null)

  const fetchSignals = useCallback(async () => {
    setLoading(true)
    const params = new URLSearchParams()
    if (filters.competitor_id) params.set('competitor_id', filters.competitor_id)
    if (filters.signal_type) params.set('signal_type', filters.signal_type)
    if (filters.impact_level) params.set('impact_level', filters.impact_level)
    if (!filters.show_dismissed) params.set('dismissed', 'false')
    params.set('limit', '100')
    try {
      const { data } = await api.get(`/signals/?${params}`)
      setSignals(data)
      if (data.length) latestId.current = data[0].id
    } finally { setLoading(false) }
  }, [filters])

  useEffect(() => {
    fetchSignals()
    api.get('/competitors/').then(r => setCompetitors(r.data)).catch(() => {})
  }, [fetchSignals])

  // Auto-refresh every 60s
  useEffect(() => {
    const interval = setInterval(async () => {
      if (!latestId.current) return
      try {
        const { data } = await api.get(`/signals/?limit=5&after=${latestId.current}&dismissed=false`)
        if (data.length) {
          setSignals(prev => [...data, ...prev])
          latestId.current = data[0].id
        }
      } catch {}
    }, 60000)
    return () => clearInterval(interval)
  }, [])

  const handleDismiss = async (id) => {
    await api.patch(`/signals/${id}/dismiss`)
    setSignals(prev => prev.map(s => s.id === id ? { ...s, is_dismissed: true } : s))
  }

  const handleBulkDismiss = async () => {
    await Promise.all([...selected].map(id => api.patch(`/signals/${id}/dismiss`)))
    setSignals(prev => prev.map(s => selected.has(s.id) ? { ...s, is_dismissed: true } : s))
    setSelected(new Set())
  }

  const toggleSelect = (id) => {
    setSelected(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const setFilter = (k, v) => setFilters(f => ({ ...f, [k]: v }))

  const visibleSignals = filters.show_dismissed ? signals : signals.filter(s => !s.is_dismissed)
  const groups = groupByDate(visibleSignals)
  const criticalCount = signals.filter(s => s.impact_level === 'critical' && !s.is_dismissed).length
  const weekCount = signals.filter(s => {
    const d = new Date(s.detected_at)
    return isThisWeek(d) || isToday(d) || isYesterday(d)
  }).length

  return (
    <div className="space-y-5 fade-in">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Signal Feed</h1>
          <p className="text-slate-500 text-sm mt-0.5">
            {weekCount} signals this week
            {criticalCount > 0 && <span className="text-red-400 font-semibold">, {criticalCount} critical</span>}
          </p>
        </div>
        {selected.size > 0 && (
          <button onClick={handleBulkDismiss} className="btn-secondary text-xs">
            Dismiss {selected.size} selected
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="card p-3 flex flex-wrap gap-3 items-end">
        <div>
          <label className="label text-[10px]">Competitor</label>
          <select className="input text-xs py-1.5 w-44" value={filters.competitor_id}
            onChange={e => setFilter('competitor_id', e.target.value)}>
            <option value="">All competitors</option>
            {competitors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label text-[10px]">Signal Type</label>
          <select className="input text-xs py-1.5 w-40" value={filters.signal_type}
            onChange={e => setFilter('signal_type', e.target.value)}>
            <option value="">All types</option>
            {SIGNAL_TYPES.map(t => <option key={t} value={t}>{t.replace(/_/g, ' ')}</option>)}
          </select>
        </div>
        <div>
          <label className="label text-[10px]">Impact</label>
          <select className="input text-xs py-1.5 w-32" value={filters.impact_level}
            onChange={e => setFilter('impact_level', e.target.value)}>
            <option value="">All levels</option>
            {IMPACT_LEVELS.map(l => <option key={l} value={l}>{l}</option>)}
          </select>
        </div>
        <label className="flex items-center gap-2 cursor-pointer mt-4">
          <div
            onClick={() => setFilter('show_dismissed', !filters.show_dismissed)}
            className={`w-9 h-5 rounded-full transition-colors relative cursor-pointer ${
              filters.show_dismissed ? 'bg-sky-500' : 'bg-slate-700'
            }`}
          >
            <div className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${
              filters.show_dismissed ? 'translate-x-4' : 'translate-x-0.5'
            }`} />
          </div>
          <span className="text-xs text-slate-400">Show dismissed</span>
        </label>
        <button onClick={fetchSignals} className="btn-ghost text-xs mt-4">↻ Refresh</button>
      </div>

      {/* Groups */}
      {loading ? (
        <div className="flex items-center justify-center h-40 text-slate-500 text-sm">
          <svg className="animate-spin w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
          </svg>
          Loading signals…
        </div>
      ) : visibleSignals.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-slate-500 text-sm">No signals match your filters.</p>
        </div>
      ) : (
        Object.entries(groups).map(([group, items]) => items.length === 0 ? null : (
          <div key={group}>
            <div className="flex items-center gap-3 mb-3">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-widest">{group}</span>
              <div className="flex-1 border-t border-slate-800" />
              <span className="text-xs text-slate-600">{items.length}</span>
            </div>
            <div className="space-y-3">
              {items.map(s => (
                <div key={s.id} className="flex gap-2 items-start">
                  <input
                    type="checkbox"
                    checked={selected.has(s.id)}
                    onChange={() => toggleSelect(s.id)}
                    className="mt-3.5 accent-sky-500 shrink-0"
                  />
                  <div className="flex-1">
                    <SignalCard signal={s} onDismiss={handleDismiss} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))
      )}
    </div>
  )
}
