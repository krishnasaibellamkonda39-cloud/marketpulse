import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const navItems = [
  { to: '/', label: 'Dashboard', icon: '⚡' },
  { to: '/signals', label: 'Signals', icon: '📡' },
  { to: '/battlecards', label: 'Battlecards', icon: '🗡️' },
  { to: '/briefs', label: 'Briefs', icon: '📋' },
  { to: '/settings', label: 'Settings', icon: '⚙️' },
]

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => { logout(); navigate('/login') }

  return (
    <nav className="border-b border-slate-800 bg-slate-950/80 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-[1400px] mx-auto px-4 sm:px-6">
        <div className="flex items-center justify-between h-14">
          {/* Logo */}
          <NavLink to="/" className="flex items-center gap-2 group">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-sky-400 to-teal-400 flex items-center justify-center text-sm font-bold text-slate-950">
              M
            </div>
            <span className="font-bold text-slate-100 tracking-tight">
              Market<span className="text-sky-400">Pulse</span>
            </span>
          </NavLink>

          {/* Nav links */}
          <div className="hidden md:flex items-center gap-1">
            {navItems.map(item => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-sky-500/10 text-sky-400'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
                  }`
                }
              >
                <span className="text-base leading-none">{item.icon}</span>
                {item.label}
              </NavLink>
            ))}
          </div>

          {/* User */}
          <div className="flex items-center gap-3">
            <div className="hidden sm:flex flex-col items-end">
              <span className="text-xs font-semibold text-slate-300">{user?.company_name || user?.full_name}</span>
              <span className="text-xs text-slate-500">{user?.email}</span>
            </div>
            <button onClick={handleLogout} className="btn-ghost text-xs">Sign out</button>
          </div>
        </div>

        {/* Mobile nav */}
        <div className="flex md:hidden gap-1 pb-2 overflow-x-auto">
          {navItems.map(item => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                  isActive ? 'bg-sky-500/10 text-sky-400' : 'text-slate-400 hover:text-slate-200'
                }`
              }
            >
              {item.icon} {item.label}
            </NavLink>
          ))}
        </div>
      </div>
    </nav>
  )
}
