// Word-level diff using LCS algorithm — no external library
function lcs(a, b) {
  const m = a.length, n = b.length
  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0))
  for (let i = 1; i <= m; i++)
    for (let j = 1; j <= n; j++)
      dp[i][j] = a[i-1] === b[j-1] ? dp[i-1][j-1] + 1 : Math.max(dp[i-1][j], dp[i][j-1])
  return dp
}

function diffWords(oldText, newText) {
  if (!oldText && !newText) return { oldParts: [], newParts: [] }
  const oldWords = (oldText || '').split(/(\s+)/)
  const newWords = (newText || '').split(/(\s+)/)

  const dp = lcs(oldWords, newWords)
  const oldParts = [], newParts = []

  let i = oldWords.length, j = newWords.length
  const ops = []
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && oldWords[i-1] === newWords[j-1]) {
      ops.unshift({ type: 'equal', word: oldWords[i-1] })
      i--; j--
    } else if (j > 0 && (i === 0 || dp[i][j-1] >= dp[i-1][j])) {
      ops.unshift({ type: 'add', word: newWords[j-1] })
      j--
    } else {
      ops.unshift({ type: 'remove', word: oldWords[i-1] })
      i--
    }
  }

  ops.forEach(op => {
    if (op.type === 'equal') {
      oldParts.push({ text: op.word, type: 'equal' })
      newParts.push({ text: op.word, type: 'equal' })
    } else if (op.type === 'remove') {
      oldParts.push({ text: op.word, type: 'remove' })
    } else {
      newParts.push({ text: op.word, type: 'add' })
    }
  })

  return { oldParts, newParts }
}

function DiffPanel({ parts, label }) {
  return (
    <div className="flex-1 min-w-0">
      <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 px-1">{label}</div>
      <div className="bg-slate-950 rounded-lg p-3 text-xs leading-relaxed font-mono overflow-auto max-h-64 border border-slate-800">
        {parts.length === 0 ? (
          <span className="text-slate-600 italic">No content</span>
        ) : parts.map((p, i) => {
          if (p.type === 'remove') return (
            <span key={i} className="bg-red-500/20 text-red-300 line-through decoration-red-500">{p.text}</span>
          )
          if (p.type === 'add') return (
            <span key={i} className="bg-green-500/20 text-green-300">{p.text}</span>
          )
          return <span key={i} className="text-slate-400">{p.text}</span>
        })}
      </div>
    </div>
  )
}

export default function DiffViewer({ previousText, currentText, diffScore }) {
  if (!previousText && !currentText) {
    return (
      <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs text-slate-500 italic">
        No diff data available for this signal.
      </div>
    )
  }

  // Truncate for performance
  const old_ = (previousText || '').slice(0, 3000)
  const new_ = (currentText || '').slice(0, 3000)
  const { oldParts, newParts } = diffWords(old_, new_)
  const pct = Math.round((diffScore || 0) * 100)

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <p className="text-xs font-semibold text-slate-400">Content Diff</p>
        <span className={`text-xs font-bold px-2 py-0.5 rounded ${
          pct > 30 ? 'bg-red-500/20 text-red-300' :
          pct > 10 ? 'bg-yellow-500/20 text-yellow-300' :
                     'bg-green-500/20 text-green-300'
        }`}>
          {pct}% of content changed
        </span>
      </div>
      <div className="flex gap-3">
        <DiffPanel parts={oldParts} label="Previous" />
        <DiffPanel parts={newParts} label="Current" />
      </div>
    </div>
  )
}
