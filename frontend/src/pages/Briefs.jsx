import { useState, useEffect } from 'react'
import { format } from 'date-fns'
import api from '../api/client'

function UrgencyBadge({ urgency }) {
  const low = urgency?.toLowerCase() || ''
  const cls = low.includes('immediate') ? 'bg-red-500/20 text-red-300 border-red-500/30'
    : low.includes('high') ? 'bg-orange-500/20 text-orange-300 border-orange-500/30'
    : 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30'
  return <span className={`badge border text-[10px] px-2 py-0.5 ${cls}`}>{urgency}</span>
}

function OwnerBadge({ owner }) {
  const cls = {
    Sales: 'bg-blue-500/20 text-blue-300', Marketing: 'bg-pink-500/20 text-pink-300',
    Product: 'bg-violet-500/20 text-violet-300', Leadership: 'bg-amber-500/20 text-amber-300'
  }[owner] || 'bg-slate-700 text-slate-400'
  return <span className={`badge text-[10px] px-2 py-0.5 ${cls} font-bold uppercase tracking-wide`}>{owner}</span>
}

export default function Briefs() {
  const [briefs, setBriefs] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [exporting, setExporting] = useState(false)

  useEffect(() => {
    api.get('/briefs/').then(({ data }) => {
      setBriefs(data)
      if (data.length) setSelected(data[0])
    }).finally(() => setLoading(false))
  }, [])

  const parse = (field) => { try { return JSON.parse(field || '[]') } catch { return [] } }

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      const { data } = await api.post('/briefs/generate')
      setBriefs(prev => [data, ...prev])
      setSelected(data)
    } catch { alert('Brief generation failed') }
    finally { setGenerating(false) }
  }

  const handleExport = async () => {
    if (!selected) return
    setExporting(true)
    try {
      const resp = await fetch(`/api/briefs/${selected.id}/export`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('mp_token')}` }
      })
      if (!resp.ok) { alert('PDF export requires WeasyPrint on the server.'); return }
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = 'MarketPulse_Brief.pdf'; a.click()
      URL.revokeObjectURL(url)
    } catch { alert('Export failed') }
    finally { setExporting(false) }
  }

  const threats = selected ? parse(selected.key_threats) : []
  const opportunities = selected ? parse(selected.opportunities) : []
  const actions = selected ? parse(selected.recommended_actions) : []

  return (
    <div className="fade-in">
      <div className="flex gap-6 h-[calc(100vh-120px)]">
        {/* Sidebar */}
        <div className="w-56 shrink-0 flex flex-col gap-2">
          <button onClick={handleGenerate} disabled={generating}
            className="btn-primary text-xs flex items-center justify-center gap-1.5 py-2">
            {generating
              ? <><svg className="animate-spin w-3 h-3" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>Generating…</>
              : '+ Generate New Brief'
            }
          </button>

          <div className="overflow-y-auto space-y-1 flex-1">
            {loading ? (
              <div className="text-xs text-slate-500 px-2 py-4">Loading…</div>
            ) : briefs.length === 0 ? (
              <div className="text-xs text-slate-500 px-2 py-4">No briefs yet.</div>
            ) : briefs.map(b => (
              <button
                key={b.id}
                onClick={() => setSelected(b)}
                className={`w-full text-left p-3 rounded-lg text-xs transition-colors ${
                  selected?.id === b.id
                    ? 'bg-sky-500/15 border border-sky-500/30 text-sky-300'
                    : 'hover:bg-slate-800 text-slate-400 border border-transparent'
                }`}
              >
                <div className="font-semibold text-slate-200">
                  {format(new Date(b.period_end), 'MMM d, yyyy')}
                </div>
                <div className="text-slate-500 mt-0.5">{b.signal_count} signals</div>
              </button>
            ))}
          </div>
        </div>

        {/* Main content */}
        <div className="flex-1 overflow-y-auto">
          {!selected ? (
            <div className="card h-full flex items-center justify-center text-slate-500 text-sm">
              Generate or select a brief to view it.
            </div>
          ) : (
            <div className="space-y-5">
              {/* Header */}
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h1 className="text-2xl font-bold text-slate-100">Weekly Intelligence Brief</h1>
                  <p className="text-slate-500 text-sm mt-0.5">
                    {format(new Date(selected.period_start), 'MMM d')} – {format(new Date(selected.period_end), 'MMM d, yyyy')}
                    {' · '}{selected.signal_count} signals analyzed
                  </p>
                </div>
                <button onClick={handleExport} disabled={exporting}
                  className="btn-secondary text-xs flex items-center gap-1.5 shrink-0">
                  {exporting ? 'Exporting…' : '⬇ Download PDF'}
                </button>
              </div>

              {/* Executive Summary */}
              {selected.executive_summary && (
                <div className="card p-6">
                  <h2 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-4">Executive Summary</h2>
                  {selected.executive_summary.split('\n\n').map((para, i) => (
                    <p key={i} className={`text-slate-300 leading-relaxed ${i === 0 ? 'text-base' : 'text-sm mt-3'}`}>
                      {para}
                    </p>
                  ))}
                </div>
              )}

              {/* Key Threats */}
              {threats.length > 0 && (
                <div>
                  <h2 className="section-title">🚨 Key Threats</h2>
                  <div className="space-y-3">
                    {threats.map((t, i) => (
                      <div key={i} className="card p-4 border-l-2 border-l-red-500">
                        <div className="flex items-start justify-between gap-3 mb-2">
                          <span className="text-xs font-bold text-slate-300 bg-slate-800 px-2 py-0.5 rounded">{t.competitor}</span>
                          <UrgencyBadge urgency={t.urgency} />
                        </div>
                        <p className="text-sm font-semibold text-slate-100 mb-2">{t.threat}</p>
                        <div className="flex items-start gap-1.5">
                          <span className="text-xs text-sky-400 font-semibold shrink-0">→ Response:</span>
                          <p className="text-xs text-slate-400 leading-relaxed">{t.recommended_response}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Opportunities */}
              {opportunities.length > 0 && (
                <div>
                  <h2 className="section-title">💡 Opportunities</h2>
                  <div className="space-y-3">
                    {opportunities.map((o, i) => (
                      <div key={i} className="card p-4 border-l-2 border-l-emerald-500 bg-emerald-950/10">
                        <div className="flex items-center gap-2 mb-2">
                          <span className="text-xs font-bold text-slate-300 bg-slate-800 px-2 py-0.5 rounded">{o.competitor}</span>
                        </div>
                        <p className="text-sm font-semibold text-emerald-300 mb-1">{o.our_opportunity}</p>
                        <p className="text-xs text-slate-500 mb-2">Their weakness: {o.weakness}</p>
                        <div className="flex items-start gap-1.5">
                          <span className="text-xs text-emerald-400 font-semibold shrink-0">→</span>
                          <p className="text-xs text-slate-400 leading-relaxed">{o.how_to_exploit}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Recommended Actions */}
              {actions.length > 0 && (
                <div>
                  <h2 className="section-title">✅ Recommended Actions</h2>
                  <div className="card divide-y divide-slate-800">
                    {actions.map((a, i) => (
                      <div key={i} className="flex items-start gap-4 p-4">
                        <div className="w-7 h-7 rounded-full bg-sky-500/20 text-sky-400 text-xs font-bold flex items-center justify-center shrink-0">
                          {i + 1}
                        </div>
                        <div className="flex-1">
                          <p className="text-sm font-semibold text-slate-100 mb-1.5">{a.action}</p>
                          <div className="flex items-center gap-2 mb-1.5">
                            <OwnerBadge owner={a.owner} />
                            <span className="text-xs text-slate-500">Due: {a.deadline}</span>
                          </div>
                          <p className="text-xs text-slate-500 leading-relaxed">{a.rationale}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
