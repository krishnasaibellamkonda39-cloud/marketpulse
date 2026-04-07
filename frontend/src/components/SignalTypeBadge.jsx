const TYPE_CONFIG = {
  pricing_change:    { label: 'Pricing',        color: 'bg-violet-500/15 text-violet-300 border-violet-500/30', icon: '💰' },
  hiring_signal:     { label: 'Hiring',         color: 'bg-blue-500/15 text-blue-300 border-blue-500/30',     icon: '👥' },
  review_trend:      { label: 'Reviews',        color: 'bg-amber-500/15 text-amber-300 border-amber-500/30',  icon: '⭐' },
  product_launch:    { label: 'Product Launch', color: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30', icon: '🚀' },
  new_feature:       { label: 'New Feature',    color: 'bg-teal-500/15 text-teal-300 border-teal-500/30',    icon: '✨' },
  messaging_shift:   { label: 'Messaging',      color: 'bg-pink-500/15 text-pink-300 border-pink-500/30',    icon: '📢' },
  leadership_change: { label: 'Leadership',     color: 'bg-orange-500/15 text-orange-300 border-orange-500/30', icon: '👤' },
  funding:           { label: 'Funding',        color: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/30', icon: '💵' },
  other:             { label: 'Other',          color: 'bg-slate-500/15 text-slate-300 border-slate-500/30', icon: '📌' },
}

export default function SignalTypeBadge({ type, size = 'sm' }) {
  const cfg = TYPE_CONFIG[type] || TYPE_CONFIG.other
  const sz = size === 'xs' ? 'text-[10px] px-1.5 py-0.5' : 'text-xs px-2 py-0.5'
  return (
    <span className={`badge border ${cfg.color} ${sz} gap-1`}>
      <span>{cfg.icon}</span>
      {cfg.label}
    </span>
  )
}

export function ImpactBadge({ level }) {
  const config = {
    critical: 'bg-red-500/20 text-red-300 border-red-500/40',
    high:     'bg-orange-500/20 text-orange-300 border-orange-500/40',
    medium:   'bg-yellow-500/20 text-yellow-300 border-yellow-500/40',
    low:      'bg-slate-500/20 text-slate-400 border-slate-500/30',
  }
  return (
    <span className={`badge border text-[10px] px-1.5 py-0.5 uppercase tracking-wide font-bold ${config[level] || config.low}`}>
      {level}
    </span>
  )
}
