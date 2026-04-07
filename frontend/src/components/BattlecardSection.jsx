import { useState } from 'react'

export function ListSection({ title, items, icon, accentClass = 'text-slate-300' }) {
  if (!items?.length) return null
  return (
    <div>
      <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">{title}</h4>
      <ul className="space-y-1.5">
        {items.map((item, i) => (
          <li key={i} className="flex items-start gap-2 text-sm">
            <span className={`shrink-0 mt-0.5 ${accentClass}`}>{icon}</span>
            <span className="text-slate-300 leading-snug">{item}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function ObjectionAccordion({ objections }) {
  const [openIdx, setOpenIdx] = useState(null)
  if (!objections?.length) return null
  return (
    <div className="space-y-2">
      {objections.map((obj, i) => (
        <div key={i} className="border border-slate-800 rounded-lg overflow-hidden">
          <button
            className="w-full text-left px-4 py-3 flex items-center justify-between gap-3 hover:bg-slate-800/50 transition-colors"
            onClick={() => setOpenIdx(openIdx === i ? null : i)}
          >
            <span className="text-sm font-medium text-slate-200">"{obj.objection}"</span>
            <svg
              className={`w-4 h-4 text-slate-500 shrink-0 transition-transform ${openIdx === i ? 'rotate-180' : ''}`}
              fill="none" viewBox="0 0 24 24" stroke="currentColor"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          </button>
          {openIdx === i && (
            <div className="px-4 py-3 bg-slate-900 border-t border-slate-800">
              <p className="text-sm text-emerald-300 leading-relaxed">{obj.response}</p>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
