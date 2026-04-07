import { useNavigate } from 'react-router-dom'
import ThreatMeter from './ThreatMeter'

const CATEGORY_BADGE = {
  direct:   'bg-red-500/15 text-red-300 border-red-500/30',
  indirect: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  emerging: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
}

export default function CompetitorCard({ competitor, signalDelta }) {
  const navigate = useNavigate()
  return (
    <div
      className="card-hover p-4 flex items-center gap-4 group"
      onClick={() => navigate(`/competitors/${competitor.id}`)}
    >
      {/* Avatar */}
      <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-slate-700 to-slate-800 flex items-center justify-center text-lg font-bold text-slate-300 shrink-0 group-hover:from-sky-900 group-hover:to-slate-800 transition-all">
        {competitor.name[0]}
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-0.5">
          <span className="font-semibold text-slate-100 text-sm truncate">{competitor.name}</span>
          <span className={`badge border text-[10px] px-1.5 py-0.5 ${CATEGORY_BADGE[competitor.category] || CATEGORY_BADGE.emerging}`}>
            {competitor.category}
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span>{competitor.signal_count_7d || 0} signals this week</span>
          {competitor.hq_location && <span>📍 {competitor.hq_location}</span>}
        </div>
      </div>

      {/* Threat meter */}
      <div className="shrink-0">
        <ThreatMeter score={competitor.threat_score} size={56} />
      </div>

      {/* Arrow */}
      <svg className="w-4 h-4 text-slate-600 group-hover:text-slate-400 transition-colors shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
      </svg>
    </div>
  )
}
