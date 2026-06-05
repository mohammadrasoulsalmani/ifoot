import { useState, useEffect } from 'react'
import { api, getAdminId, setAdminId } from './api'

function Login({ onLogin }) {
  const [id, setId] = useState('')
  return (
    <div style={{ display:'flex', minHeight:'100vh', alignItems:'center', justifyContent:'center' }}>
      <div style={{ background:'var(--card)', padding:'2rem', borderRadius:12, border:'1px solid var(--border)', width:360 }}>
        <h1>⚽ Footino Admin (React)</h1>
        <input value={id} onChange={e => setId(e.target.value)} placeholder="Admin Telegram ID" style={inputStyle} />
        <button style={btnStyle} onClick={() => { setAdminId(id); onLogin(id) }}>Login</button>
      </div>
    </div>
  )
}

const inputStyle = { width:'100%', padding:'.6rem', margin:'.5rem 0', borderRadius:8, border:'1px solid var(--border)', background:'#0f172a', color:'var(--text)' }
const btnStyle = { width:'100%', padding:'.6rem', margin:'.5rem 0', borderRadius:8, border:'none', background:'var(--accent)', color:'#052e16', fontWeight:600, cursor:'pointer' }

function Overview() {
  const [stats, setStats] = useState(null)
  useEffect(() => { api('/admin/stats').then(setStats).catch(console.error) }, [])
  if (!stats) return <p>Loading...</p>
  const items = [
    ['Users', stats.total_users], ['Stages', stats.total_stages], ['Matches', stats.total_matches],
    ['Pending Payments', stats.pending_payments], ['Collected', stats.total_collected],
  ]
  return (
    <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(160px,1fr))', gap:'1rem' }}>
      {items.map(([l,v]) => (
        <div key={l} style={{ background:'var(--card)', padding:'1rem', borderRadius:12, border:'1px solid var(--border)' }}>
          <div style={{ color:'var(--muted)', fontSize:'.85rem' }}>{l}</div>
          <div style={{ fontSize:'1.5rem', fontWeight:700 }}>{v}</div>
        </div>
      ))}
    </div>
  )
}

export default function App() {
  const [admin, setAdmin] = useState(getAdminId())
  const [tab, setTab] = useState('overview')
  if (!admin) return <Login onLogin={setAdmin} />

  const tabs = ['overview', 'stages', 'payments', 'users']
  return (
    <div style={{ display:'flex', minHeight:'100vh' }}>
      <aside style={{ width:200, background:'var(--card)', padding:'1rem', borderRight:'1px solid var(--border)' }}>
        <h2 style={{ color:'var(--accent)', marginBottom:'1rem' }}>Footino</h2>
        {tabs.map(t => (
          <div key={t} onClick={() => setTab(t)} style={{ padding:'.5rem', cursor:'pointer', color: tab===t ? 'var(--text)' : 'var(--muted)' }}>
            {t.charAt(0).toUpperCase()+t.slice(1)}
          </div>
        ))}
      </aside>
      <main style={{ flex:1, padding:'1.5rem' }}>
        <h1 style={{ marginBottom:'1rem' }}>{tab.charAt(0).toUpperCase()+tab.slice(1)}</h1>
        {tab === 'overview' && <Overview />}
        {tab !== 'overview' && <p style={{ color:'var(--muted)' }}>Use the built-in admin at <a href="/admin" style={{ color:'var(--accent)' }}>/admin</a> for full {tab} management.</p>}
      </main>
    </div>
  )
}
