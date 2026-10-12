import { useEffect, useState } from 'react'
import {
  ArrowUpRight, Plane, Hotel, MapPin, CalendarDays, Wallet,
  Compass, Sun, Moon, Sparkles, ChevronRight, Clock3, ShieldCheck,
  CircleCheck, CircleDashed, SlidersHorizontal, Plus, Menu,
} from 'lucide-react'

type Theme = 'light' | 'dark'

const agents = [
  { name: 'Preference analyst', detail: 'Trip brief is ready for confirmation', status: 'Ready', icon: Compass },
  { name: 'Flight researcher', detail: 'Provider connection will be configured in milestone 005', status: 'Planned', icon: Plane },
  { name: 'Stay researcher', detail: 'Provider adapter will be configured in milestone 006', status: 'Planned', icon: Hotel },
  { name: 'Local explorer', detail: 'Places and activity sources are not connected yet', status: 'Planned', icon: MapPin },
]

function getInitialTheme(): Theme {
  const saved = localStorage.getItem('wayfarer-theme')
  if (saved === 'dark' || saved === 'light') return saved
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export default function App() {
  const [theme, setTheme] = useState<Theme>(getInitialTheme)
  const [destination, setDestination] = useState('Kyoto, Japan')
  const [origin, setOrigin] = useState('Bengaluru, India')
  const [dates, setDates] = useState('12–19 Apr 2027')
  const [budget, setBudget] = useState('₹1,20,000')
  const [travellers, setTravellers] = useState('2 travellers')
  const [notice, setNotice] = useState('This is a planning preview. Live travel providers are not connected yet.')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('wayfarer-theme', theme)
  }, [theme])

  function createDraft() {
    setNotice(`Trip brief drafted: ${origin} → ${destination} · ${dates} · ${travellers} · ${budget}. Preference parsing and live research arrive in upcoming milestones.`)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" aria-label="Wayfarer home">
          <span className="brand-mark"><Compass size={21} strokeWidth={1.8} /></span>
          <span>wayfarer<span className="brand-period">.</span><small>TRAVEL, THOUGHTFULLY PLANNED</small></span>
        </a>
        <div className="nav-label">WORKSPACE</div>
        <nav className="nav-list" aria-label="Main navigation">
          <a className="nav-item active" href="#overview"><Compass size={17} /> Overview</a>
          <a className="nav-item" href="#trips"><MapPin size={17} /> My trips <span className="nav-count">0</span></a>
          <a className="nav-item" href="#research"><Sparkles size={17} /> Agent research</a>
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <div className="note-icon"><ShieldCheck size={17} /></div>
            <strong>Research you can trust</strong>
            <p>Sources, timestamps and clear estimates. No pretend bookings.</p>
          </div>
          <div className="profile-row">
            <div className="avatar">W</div>
            <div><strong>Guest traveller</strong><small>Local preview</small></div>
            <span className="online-dot" />
          </div>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div className="mobile-brand"><Compass size={20} /> wayfarer.</div>
          <div className="breadcrumb">Workspace <ChevronRight size={14} /> <strong>Overview</strong></div>
          <div className="top-actions">
            <span className="preview-label"><span /> PREVIEW MODE</span>
            <button className="icon-button theme-button" onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')} aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`} title="Toggle theme">
              {theme === 'light' ? <Moon size={17} /> : <Sun size={17} />}
            </button>
            <button className="avatar small-avatar" aria-label="Guest profile">W</button>
          </div>
        </header>

        <div className="page-wrap">
          <section className="welcome-row">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> YOUR NEXT CHAPTER STARTS HERE</div>
              <h1>Make room for<br /><em>somewhere new.</em></h1>
              <p className="welcome-copy">A thoughtful trip takes more than a search tab. Tell us what you have in mind — your travel team will bring the pieces together.</p>
            </div>
            <div className="welcome-art" aria-hidden="true">
              <div className="sun-disc" />
              <div className="art-hill hill-back" />
              <div className="art-hill hill-front" />
              <div className="art-route"><span /><span /><span /></div>
              <div className="art-stamp">GO<br />FAR</div>
            </div>
          </section>

          <section className="planner-grid" id="trips">
            <div className="panel trip-panel">
              <div className="panel-heading">
                <div><span className="section-kicker">01 / START WITH A THOUGHT</span><h2>Where to next?</h2></div>
                <span className="step-pill">NEW TRIP</span>
              </div>
              <p className="panel-intro">Start with the essentials. You can refine every detail before research begins.</p>
              <div className="form-grid">
                <label className="field full-field"><span>FROM</span><div className="input-wrap"><Plane size={16} /><input value={origin} onChange={e => setOrigin(e.target.value)} /></div></label>
                <label className="field full-field"><span>GOING TO</span><div className="input-wrap"><MapPin size={16} /><input value={destination} onChange={e => setDestination(e.target.value)} /></div></label>
                <label className="field"><span>WHEN</span><div className="input-wrap"><CalendarDays size={16} /><input value={dates} onChange={e => setDates(e.target.value)} /></div></label>
                <label className="field"><span>WHO'S GOING</span><div className="input-wrap"><Compass size={16} /><select value={travellers} onChange={e => setTravellers(e.target.value)}><option>1 traveller</option><option>2 travellers</option><option>3 travellers</option><option>4 travellers</option><option>5+ travellers</option></select></div></label>
                <label className="field full-field"><span>TRIP BUDGET</span><div className="input-wrap"><Wallet size={16} /><input value={budget} onChange={e => setBudget(e.target.value)} /></div></label>
              </div>
              <button className="primary-button" onClick={createDraft}>Create trip brief <ArrowUpRight size={17} /></button>
              <p className="form-footnote"><ShieldCheck size={13} /> Nothing is booked. You'll review the plan before making decisions.</p>
              <div className="notice" role="status">{notice}</div>
            </div>

            <div className="right-column">
              <div className="panel agent-panel" id="research">
                <div className="panel-heading compact-heading"><div><span className="section-kicker">02 / YOUR RESEARCH TEAM</span><h2>Good plans take a team.</h2></div><Sparkles size={19} className="heading-sparkle" /></div>
                <p className="panel-intro">Specialist agents will work in parallel, then bring their findings together.</p>
                <div className="agent-list">
                  {agents.map((agent, index) => {
                    const Icon = agent.icon
                    return <div className="agent-row" key={agent.name}>
                      <div className="agent-icon"><Icon size={17} /></div>
                      <div className="agent-copy"><strong>{agent.name}</strong><small>{agent.detail}</small></div>
                      <span className={`agent-status ${index === 0 ? 'ready' : ''}`}>{index === 0 ? <CircleCheck size={12} /> : <CircleDashed size={12} />}{agent.status}</span>
                    </div>
                  })}
                </div>
                <div className="agent-foot"><span className="pulse-dot" /> ORCHESTRATION COMES ONLINE IN MILESTONE 010</div>
              </div>

              <div className="quote-panel">
                <div className="quote-mark">“</div>
                <p>The best journeys aren't just found. They're put together, one thoughtful detail at a time.</p>
                <div className="quote-caption"><span /> THE WAYFARER WAY</div>
              </div>
            </div>
          </section>

          <section className="bottom-section">
            <div className="bottom-heading"><div><span className="section-kicker">03 / THE WHOLE PICTURE</span><h2>One trip. Every moving part.</h2></div><span className="muted-caption">A connected plan, not scattered bookmarks.</span></div>
            <div className="feature-grid">
              <article className="feature-card"><div className="feature-icon"><Plane size={18} /></div><div><h3>Flights, compared</h3><p>Compare routes, stops, duration and total fare with source details.</p></div><span className="feature-number">01</span></article>
              <article className="feature-card"><div className="feature-icon"><Hotel size={18} /></div><div><h3>Stays that fit</h3><p>Find accommodation aligned with your dates, location and budget.</p></div><span className="feature-number">02</span></article>
              <article className="feature-card"><div className="feature-icon"><MapPin size={18} /></div><div><h3>Local discoveries</h3><p>Find places and experiences that match the way you like to travel.</p></div><span className="feature-number">03</span></article>
              <article className="feature-card"><div className="feature-icon"><Wallet size={18} /></div><div><h3>Budget, made clear</h3><p>See the full picture, including estimates, exclusions and trade-offs.</p></div><span className="feature-number">04</span></article>
            </div>
          </section>
          <footer className="footer"><span>WAYFARER © 2026</span><span>THOUGHTFUL PLANNING. CLEAR SOURCES. YOUR CALL.</span><span>BUILT FOR THE JOURNEY <Compass size={13} /></span></footer>
        </div>
      </main>
    </div>
  )
}
