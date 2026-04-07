import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { format } from 'date-fns'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, Legend
} from 'recharts'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import CompetitorCard from '../components/CompetitorCard'
import SignalCard from '../components/SignalCard'
import ThreatMeter from '../components/ThreatMeter'
import AddCompetitorModal from '../components/AddCompetitorModal'

const COLORS = ['#0ea5e9','#14b8a6','#a78bfa','#f97316','#ec4899']

function MetricCard({ label, value, sub, accent }) {
  return (
    <div className="card p-4">
      <div className={`metric-value ${accent || 'text-slate-100'}`}>{value ?? '—'}</div>
      <div className="metric-label">{label}</div>
      {sub && <div className="text-xs text-slate-500 mt-1">{sub}</div>}
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [analytics, setAnalytics] = useState(null)
  const [competitors, setCompetitors] = useState([])
  const [signals, setSignals] = useState([])
  const [showAddModal, setShowAddModal] = useState(false)
  const [latestId, setLatestId] = useState(null)

  const fetchData = useCallback(async () => {
    try {
      const [analyticsRes, competitorsRes, signalsRes] = await Promise.all([
        api.get('/analytics/overview'),
        api.get('/competitors/'),
        api.get('/signals/?limit=10'),
      ])
      setAnalytics(analyticsRes.data)
      setCompetitors(competitorsRes.data)
      setSignals(signalsRes.data)
      if (signalsRes.data.length > 0) setLatestId(signalsRes.data[0].id)
    } catch (e) { console.error(e) }
  }, [])

  useEffect(() => { fetchData() }, [fetchData])

  // Auto-refresh signals every 60s
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const url = latestId ? `/signals/?limit=5&after=${latestId}` : '/signals/?limit=5'
        const { data } = await api.get(url)
        if (data.length > 0) {
          setSignals(prev => [...data, ...prev].slice(0, 10))
          setLatestId(data[0].id)
        }
      } catch {}
    }, 60000)
    return () => clearInterval(interval)
  }, [latestId])

  const handleDismiss = async (id) => {
    await api.patch(`/signals/${id}/dismiss`)
    setSignals(prev => prev.map(s => s.id === id ? { ...s, is_dismissed: true } : s))
  }

  const todayLabel = format(new Date(), 'EEEE, MMMM d')

  return (
    <div className="space-y-6 fade-in">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Competitive Radar</h1>
          <p className="text-slate-500 text-sm mt-0.5">{todayLabel} · {user?.company_name}</p>
        </div>
        <button onClick={() => setShowAddModal(true)} className="btn-primary shrink-0">
          + Add Competitor
        </button>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard label="Competitors Tracked" value={analytics?.total_competitors} />
        <MetricCard label="Signals This Week" value={analytics?.signals_this_week} accent="text-sky-400" />
        <MetricCard
          label="Critical Alerts"
          value={analytics?.critical_signals}
          accent={analytics?.critical_signals > 0 ? 'text-red-400' : 'text-slate-100'}
        />
        <MetricCard
          label="Highest Threat"
          value={analytics?.highest_threat_score}
          sub={analytics?.highest_threat_competitor}
          accent={
            analytics?.highest_threat_score >= 70 ? 'text-red-400' :
            analytics?.highest_threat_score >= 50 ? 'text-orange-400' : 'text-slate-100'
          }
        />
      </div>

      {/* Main two-column area */}
      <div className="grid lg:grid-cols-[1fr_420px] gap-6">
        {/* Signal feed */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="section-title mb-0">Recent Signals</h2>
            <button onClick={() => navigate('/signals')} className="btn-ghost text-xs">View all →</button>
          </div>
          <div className="space-y-3">
            {signals.length === 0 ? (
              <div className="card p-8 text-center">
                <p className="text-slate-500 text-sm">No signals yet — add a competitor and trigger a scan.</p>
              </div>
            ) : signals.map(s => (
              <SignalCard key={s.id} signal={s} onDismiss={handleDismiss} />
            ))}
          </div>
        </div>

        {/* Threat leaderboard */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="section-title mb-0">Threat Leaderboard</h2>
          </div>
          <div className="card divide-y divide-slate-800">
            {competitors.length === 0 ? (
              <div className="p-6 text-center text-slate-500 text-sm">No competitors tracked yet.</div>
            ) : competitors.map(c => (
              <div
                key={c.id}
                className="flex items-center gap-3 p-3 hover:bg-slate-800/40 cursor-pointer transition-colors"
                onClick={() => navigate(`/competitors/${c.id}`)}
              >
                <div className="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center text-sm font-bold text-slate-300 shrink-0">
                  {c.name[0]}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-semibold text-slate-200 truncate">{c.name}</div>
                  <div className="text-xs text-slate-500">{c.signal_count_7d || 0} signals this week</div>
                </div>
                <ThreatMeter score={c.threat_score} size={48} />
              </div>
            ))}
          </div>

          {competitors.length > 0 && (
            <button onClick={() => setShowAddModal(true)} className="btn-secondary w-full mt-2">
              + Add Competitor
            </button>
          )}
        </div>
      </div>

      {/* Charts row */}
      {analytics && (
        <div className="grid md:grid-cols-2 gap-6">
          {/* Signals by type */}
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-slate-300 mb-4">Signals by Type (This Week)</h3>
            {analytics.signals_by_type.length === 0 ? (
              <div className="h-40 flex items-center justify-center text-slate-600 text-sm">No data</div>
            ) : (
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={analytics.signals_by_type} margin={{ left: -20 }}>
                  <XAxis dataKey="type" tick={{ fontSize: 10, fill: '#64748b' }} tickFormatter={t => t.replace('_', ' ')} />
                  <YAxis tick={{ fontSize: 10, fill: '#64748b' }} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }}
                    cursor={{ fill: 'rgba(255,255,255,0.03)' }}
                  />
                  <Bar dataKey="count" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Daily signal trend */}
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-slate-300 mb-4">Signal Activity (30 Days)</h3>
            <ResponsiveContainer width="100%" height={180}>
              <LineChart data={analytics.signal_daily_counts.slice(-14)} margin={{ left: -20 }}>
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#64748b' }} tickFormatter={d => d.slice(5)} interval={2} />
                <YAxis tick={{ fontSize: 10, fill: '#64748b' }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }}
                  cursor={{ stroke: '#334155' }}
                />
                <Line type="monotone" dataKey="count" stroke="#0ea5e9" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {showAddModal && (
        <AddCompetitorModal
          onClose={() => setShowAddModal(false)}
          onAdded={() => { fetchData(); setShowAddModal(false) }}
        />
      )}
    </div>
  )
}
