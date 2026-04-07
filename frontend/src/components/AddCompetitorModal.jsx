import { useState } from 'react'
import api from '../api/client'

export default function AddCompetitorModal({ onClose, onAdded }) {
  const [form, setForm] = useState({
    name: '', website_url: '', description: '', category: 'direct',
    hq_location: '', employee_count_estimate: ''
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const payload = { ...form }
      if (payload.employee_count_estimate) {
        payload.employee_count_estimate = parseInt(payload.employee_count_estimate)
      } else {
        delete payload.employee_count_estimate
      }
      if (!payload.hq_location) delete payload.hq_location
      await api.post('/competitors/', payload)
      onAdded()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to add competitor')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm" onClick={onClose} />
      <div className="relative card p-6 w-full max-w-lg fade-in">
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-lg font-bold text-slate-100">Add Competitor</h2>
          <button onClick={onClose} className="btn-ghost p-1">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2">
              <label className="label">Company Name *</label>
              <input className="input" value={form.name} onChange={e => set('name', e.target.value)}
                placeholder="Nexus CRM" required />
            </div>
            <div className="col-span-2">
              <label className="label">Website URL</label>
              <input className="input" value={form.website_url} onChange={e => set('website_url', e.target.value)}
                placeholder="https://example.com" type="url" />
            </div>
            <div className="col-span-2">
              <label className="label">Description</label>
              <textarea className="input resize-none" rows={2} value={form.description}
                onChange={e => set('description', e.target.value)}
                placeholder="What does this company do? Who do they target?" />
            </div>
            <div>
              <label className="label">Category</label>
              <select className="input" value={form.category} onChange={e => set('category', e.target.value)}>
                <option value="direct">Direct</option>
                <option value="indirect">Indirect</option>
                <option value="emerging">Emerging</option>
              </select>
            </div>
            <div>
              <label className="label">Est. Employees</label>
              <input className="input" type="number" value={form.employee_count_estimate}
                onChange={e => set('employee_count_estimate', e.target.value)} placeholder="250" />
            </div>
            <div className="col-span-2">
              <label className="label">HQ Location</label>
              <input className="input" value={form.hq_location} onChange={e => set('hq_location', e.target.value)}
                placeholder="San Francisco, CA" />
            </div>
          </div>

          {error && (
            <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">{error}</div>
          )}

          <div className="text-xs text-slate-500 bg-slate-800/50 rounded-lg p-3">
            <strong className="text-slate-400">Auto-created monitors:</strong> Homepage, Pricing page, Careers/Jobs, Blog
          </div>

          <div className="flex gap-3 pt-1">
            <button type="button" onClick={onClose} className="btn-secondary flex-1">Cancel</button>
            <button type="submit" disabled={loading} className="btn-primary flex-1 flex items-center justify-center gap-2">
              {loading && <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>}
              {loading ? 'Adding…' : 'Add Competitor'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
