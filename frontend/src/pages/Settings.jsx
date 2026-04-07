import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../api/client'

function Section({ title, children }) {
  return (
    <div className="card p-6 space-y-5">
      <h2 className="text-sm font-bold text-slate-300 uppercase tracking-wider border-b border-slate-800 pb-3">{title}</h2>
      {children}
    </div>
  )
}

function Field({ label, children, hint }) {
  return (
    <div>
      <label className="label">{label}</label>
      {children}
      {hint && <p className="text-xs text-slate-600 mt-1">{hint}</p>}
    </div>
  )
}

export default function Settings() {
  const { user, updateUser } = useAuth()
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    company_name: user?.company_name || '',
    own_positioning: user?.own_positioning || '',
    target_market: user?.target_market || '',
    weekly_brief_email: user?.weekly_brief_email || false,
    brief_day: user?.brief_day || 'monday',
  })
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState('')

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    setSaved(false)
    setError('')
    try {
      const { data } = await api.patch('/auth/me', form)
      updateUser(data)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      setError(err.response?.data?.detail || 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="max-w-2xl space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Settings</h1>
        <p className="text-slate-500 text-sm mt-0.5">Configure your competitive intelligence setup</p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* Company Profile */}
        <Section title="Company Profile">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Your Name">
              <input className="input" value={form.full_name} onChange={e => set('full_name', e.target.value)} placeholder="Alex Rivera" />
            </Field>
            <Field label="Company Name">
              <input className="input" value={form.company_name} onChange={e => set('company_name', e.target.value)} placeholder="Apex Solutions" />
            </Field>
          </div>
          <Field
            label="Your Positioning"
            hint="This is fed to the AI when generating briefs and battlecards. Be specific about your USPs."
          >
            <textarea
              className="input resize-none"
              rows={3}
              value={form.own_positioning}
              onChange={e => set('own_positioning', e.target.value)}
              placeholder="Enterprise-grade automation for mid-market ops teams at half the price of legacy vendors…"
            />
          </Field>
          <Field
            label="Target Market"
            hint="Who do you sell to? Company size, industry, role, pain points."
          >
            <textarea
              className="input resize-none"
              rows={3}
              value={form.target_market}
              onChange={e => set('target_market', e.target.value)}
              placeholder="Mid-market operations teams (50-500 employees) in SaaS, fintech…"
            />
          </Field>
        </Section>

        {/* Brief Delivery */}
        <Section title="Brief Delivery">
          <div className="flex items-center justify-between py-2">
            <div>
              <p className="text-sm font-medium text-slate-200">Weekly Brief Email</p>
              <p className="text-xs text-slate-500 mt-0.5">Receive your intelligence brief by email every week</p>
            </div>
            <div
              onClick={() => set('weekly_brief_email', !form.weekly_brief_email)}
              className={`w-11 h-6 rounded-full transition-colors relative cursor-pointer ${
                form.weekly_brief_email ? 'bg-sky-500' : 'bg-slate-700'
              }`}
            >
              <div className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
                form.weekly_brief_email ? 'translate-x-6' : 'translate-x-1'
              }`} />
            </div>
          </div>

          <Field label="Brief Day" hint="Day of the week to generate and send your brief">
            <select className="input" value={form.brief_day} onChange={e => set('brief_day', e.target.value)}>
              {['monday','tuesday','wednesday','thursday','friday'].map(d => (
                <option key={d} value={d}>{d.charAt(0).toUpperCase() + d.slice(1)}</option>
              ))}
            </select>
          </Field>

          <div className="p-3 bg-slate-800/50 rounded-lg text-xs text-slate-500">
            <strong className="text-slate-400">Note:</strong> Email delivery requires SMTP configuration in the backend .env file.
            Briefs are always available in-app regardless of email settings.
          </div>
        </Section>

        {/* Account */}
        <Section title="Account">
          <div className="flex items-center justify-between py-1">
            <div>
              <p className="text-sm text-slate-300">Email address</p>
              <p className="text-xs text-slate-500 mt-0.5">{user?.email}</p>
            </div>
            <span className="badge bg-slate-800 text-slate-400 text-xs">Cannot change</span>
          </div>
          <div className="flex items-center justify-between py-1">
            <div>
              <p className="text-sm text-slate-300">Member since</p>
              <p className="text-xs text-slate-500 mt-0.5">
                {user?.created_at ? new Date(user.created_at).toLocaleDateString('en-US', { month: 'long', year: 'numeric' }) : '—'}
              </p>
            </div>
          </div>
        </Section>

        {/* API Status */}
        <Section title="System Status">
          <div className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-400">Scheduler</span>
              <span className="flex items-center gap-1.5 text-emerald-400">
                <span className="relative w-2 h-2">
                  <span className="block w-2 h-2 rounded-full bg-emerald-400 absolute" />
                  <span className="animate-ping block w-2 h-2 rounded-full bg-emerald-400 absolute opacity-75" />
                </span>
                Running
              </span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-400">Daily scrape</span>
              <span className="text-slate-300 font-mono text-xs">06:00 UTC</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-400">Weekly brief</span>
              <span className="text-slate-300 font-mono text-xs">Monday 07:00 UTC</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-400">AI (Gemini)</span>
              <span className={`text-xs font-semibold ${
                import.meta.env.VITE_HAS_AI ? 'text-emerald-400' : 'text-amber-400'
              }`}>
                Configured via .env
              </span>
            </div>
          </div>
        </Section>

        {/* Save */}
        {error && (
          <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-3">{error}</div>
        )}

        <div className="flex items-center gap-3">
          <button type="submit" disabled={saving} className="btn-primary flex items-center gap-2 px-6">
            {saving && <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>}
            {saving ? 'Saving…' : 'Save Changes'}
          </button>
          {saved && <span className="text-sm text-emerald-400 flex items-center gap-1.5">✓ Saved</span>}
        </div>
      </form>
    </div>
  )
}
