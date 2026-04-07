import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Navbar from './components/Navbar'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import CompetitorDetail from './pages/CompetitorDetail'
import SignalFeed from './pages/SignalFeed'
import Battlecards from './pages/Battlecards'
import BattlecardDetail from './pages/BattlecardDetail'
import Briefs from './pages/Briefs'
import Settings from './pages/Settings'

function Protected({ children }) {
  const { user, loading } = useAuth()
  if (loading) return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="flex items-center gap-3 text-slate-400">
        <svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
        </svg>
        Loading MarketPulse...
      </div>
    </div>
  )
  if (!user) return <Navigate to="/login" replace />
  return children
}

function Layout({ children }) {
  return (
    <div className="min-h-screen bg-slate-950">
      <Navbar />
      <main className="max-w-[1400px] mx-auto px-4 sm:px-6 py-6">
        {children}
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<Protected><Layout><Dashboard /></Layout></Protected>} />
          <Route path="/competitors/:id" element={<Protected><Layout><CompetitorDetail /></Layout></Protected>} />
          <Route path="/signals" element={<Protected><Layout><SignalFeed /></Layout></Protected>} />
          <Route path="/battlecards" element={<Protected><Layout><Battlecards /></Layout></Protected>} />
          <Route path="/battlecards/:id" element={<Protected><Layout><BattlecardDetail /></Layout></Protected>} />
          <Route path="/briefs" element={<Protected><Layout><Briefs /></Layout></Protected>} />
          <Route path="/settings" element={<Protected><Layout><Settings /></Layout></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
