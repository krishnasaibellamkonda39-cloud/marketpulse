import { useState } from 'react'
import { formatDistanceToNow } from 'date-fns'
import SignalTypeBadge, { ImpactBadge } from './SignalTypeBadge'
import DiffViewer from './DiffViewer'
import api from '../api/client'

export default function SignalCard({ signal, onDismiss, expanded = false }) {
  const [showEvidence, setShowEvidence] = useState(false)
  const [showDiff, setShowDiff] = useState(false)
  const [diffData, setDiffData] = useState(null)
  const [loadingDiff, setLoadingDiff] = useState(false)

  const timeAgo = formatDistanceToNow(new Date(signal.detected_at), { addSuffix: true })

  const loadDiff = async () => {
    if (diffData) { setShowDiff(v => !v); return }
    setLoadingDiff(true)
    try {
      const { data } = await api.get(`/signals/${signal.id}/snapshot`)
      setDiffData(data)
      setShowDiff(true)
    } catch { setDiffData({ previous_text: null, current_text: null, diff_score: 0 }) }
    finally { setLoadingDiff(false) }
  }

  const borderColor = {
    critical: 'border-l-red-500',
    high:     'border-l-orange-500',
    medium:   'border-l-yellow-500',
    low:      'border-l-slate-600',
  }[signal.impact_level] || 'border-l-slate-600'

  return (
    <div className={`card border-l-2 ${borderColor} p-4 fade-in`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-1.5 mb-2">
            {signal.competitor_name && (
              <span className="text-xs font-bold text-slate-300 bg-slate-800 px-2 py-0.5 rounded-md">
                {signal.competitor_name}
              </span>
            )}
            <SignalTypeBadge type={signal.signal_type} />
            <ImpactBadge level={signal.impact_level} />
            <span className="text-xs text-slate-500 ml-auto">{timeAgo}</span>
          </div>
          <h3 className="font-semibold text-slate-100 text-sm leading-snug mb-1">{signal.title}</h3>
          {signal.description && (
            <p className="text-xs text-slate-400 leading-relaxed line-clamp-2">{signal.description}</p>
          )}
          {signal.strategic_implication && (
            <div className="mt-2 flex items-start gap-1.5">
              <span className="text-xs text-sky-400 font-semibold shrink-0">→ Implication:</span>
              <p className="text-xs text-sky-300/80 leading-relaxed">{signal.strategic_implication}</p>
            </div>
          )}
        </div>
      </div>

      {/* Action buttons */}
      <div className="flex items-center gap-2 mt-3 pt-3 border-t border-slate-800">
        <button onClick={() => setShowEvidence(v => !v)} className="btn-ghost text-xs py-1">
          {showEvidence ? 'Hide' : 'View'} Evidence
        </button>
        {signal.snapshot_id && (
          <button onClick={loadDiff} disabled={loadingDiff} className="btn-ghost text-xs py-1">
            {loadingDiff ? 'Loading…' : showDiff ? 'Hide Diff' : 'View Diff'}
          </button>
        )}
        {!signal.is_dismissed && onDismiss && (
          <button onClick={() => onDismiss(signal.id)} className="btn-ghost text-xs py-1 text-slate-500 hover:text-slate-300 ml-auto">
            Dismiss
          </button>
        )}
        {signal.is_dismissed && (
          <span className="ml-auto text-xs text-slate-600 italic">Dismissed</span>
        )}
      </div>

      {/* Evidence */}
      {showEvidence && signal.raw_evidence && (
        <div className="mt-3 p-3 bg-slate-950 rounded-lg border border-slate-800">
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Raw Evidence</p>
          <pre className="text-xs text-slate-400 whitespace-pre-wrap font-mono leading-relaxed overflow-auto max-h-48">
            {signal.raw_evidence}
          </pre>
        </div>
      )}

      {/* Diff */}
      {showDiff && diffData && (
        <div className="mt-3">
          <DiffViewer
            previousText={diffData.previous_text}
            currentText={diffData.current_text}
            diffScore={diffData.diff_score}
          />
        </div>
      )}
    </div>
  )
}
