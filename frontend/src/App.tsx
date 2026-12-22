import { useEffect, useState } from 'react'
import {
  ArrowUpRight, Plane, Hotel, MapPin, CalendarDays, Wallet,
  Compass, Sun, Moon, Sparkles, ChevronRight, ShieldCheck,
  CircleCheck, AlertTriangle, Clock, ExternalLink,
  RotateCcw, Check, Tag, Info, Layers, RefreshCw, X, Menu, Trash2
} from 'lucide-react'
import {
  TripPlan,
  ParsedPreferenceResult,
  Currency,
  TravelPace,
  ProviderSource,
  AgentResultEnvelope,
} from './types'
import {
  parsePreference,
  createTrip,
  confirmTripBrief,
  runOrchestration,
  listTrips,
  getTrip,
  updateTrip,
  updateSelection,
  deleteTrip,
} from './api'
import { Listbox } from './Listbox'

type Theme = 'light' | 'dark'
type ActiveTab = 'overview' | 'flights' | 'hotels' | 'activities' | 'itinerary' | 'budget'
type AppView = 'planner' | 'workspace' | 'saved'

const DEFAULT_INTEREST_SUGGESTIONS = [
  'Culinary & Food', 'History & Heritage', 'Art & Museums',
  'Nature & Hiking', 'Architecture', 'Local Markets',
  'Religious Sites', 'Beaches', 'Photography'
]

function SourceLink({ source, detail }: { source: ProviderSource; detail?: string }) {
  let host = ''
  if (source.url) {
    try { host = new URL(source.url).hostname.replace(/^www\./, '') } catch { host = '' }
  }
  return (
    <>
      {source.provider}
      {detail ? ` · ${detail}` : ''}
      {host ? (
        <>
          {' · '}
          <a className="source-link" href={source.url} target="_blank" rel="noopener noreferrer" title={`Open ${source.url}`}>
            {host} <ExternalLink size={11} aria-hidden="true" />
          </a>
        </>
      ) : source.freshness === 'demo' ? ' · sample data, no listing' : ''}
    </>
  )
}

function agentFreshnessLabel(envelope: AgentResultEnvelope): string {
  const freshness = envelope.sources[0]?.freshness
  return `${(freshness ?? envelope.status).toUpperCase()} (${envelope.duration_ms}ms)`
}

function getInitialTheme(): Theme {
  try {
    const saved = localStorage.getItem('wayfarer-theme')
    if (saved === 'dark' || saved === 'light') return saved
  } catch {
    // Storage can be blocked (private mode, strict privacy settings); fall back to the OS preference
  }
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

function todayIso(offsetDays = 0): string {
  const now = new Date()
  now.setDate(now.getDate() + offsetDays)
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}

export default function App() {
  const [theme, setTheme] = useState<Theme>(getInitialTheme)
  const [view, setView] = useState<AppView>('planner')
  const [activeTab, setActiveTab] = useState<ActiveTab>('overview')
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)

  // Intake state
  const [promptInput, setPromptInput] = useState('')
  const [isParsing, setIsParsing] = useState(false)
  const [parseResult, setParseResult] = useState<ParsedPreferenceResult | null>(null)

  // Form fields
  const [origin, setOrigin] = useState('London, UK')
  const [destination, setDestination] = useState('Kyoto, Japan')
  const [startDate, setStartDate] = useState('2027-04-10')
  const [endDate, setEndDate] = useState('2027-04-18')
  const [travellers, setTravellers] = useState(2)
  const [currency, setCurrency] = useState<Currency>('USD')
  const [budget, setBudget] = useState(4500)
  const [pace, setPace] = useState<TravelPace>('balanced')
  const [interests, setInterests] = useState<string[]>(['Culinary & Food', 'History & Heritage'])
  const [customInterest, setCustomInterest] = useState('')

  // Active trip & workspace state
  const [activePlan, setActivePlan] = useState<TripPlan | null>(null)
  const [isCreatingTrip, setIsCreatingTrip] = useState(false)
  const [isRunningAgents, setIsRunningAgents] = useState(false)
  const [savedTripsList, setSavedTripsList] = useState<any[]>([])
  const [statusMessage, setStatusMessage] = useState<string | null>(null)
  // Confirmations fade on their own; errors stay until dismissed.
  useEffect(() => {
    if (!statusMessage || /could not|failed|error/i.test(statusMessage)) return
    const t = window.setTimeout(() => setStatusMessage(null), 6000)
    return () => window.clearTimeout(t)
  }, [statusMessage])
  const [editingTripId, setEditingTripId] = useState<string | null>(null)
  const [isUpdatingSelection, setIsUpdatingSelection] = useState(false)
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null)

  const hasDemoData = activePlan && [
    ...activePlan.flight_options.map(({ source }) => source),
    ...activePlan.hotel_options.map(({ source }) => source),
    ...activePlan.activity_options.map(({ source }) => source),
    ...Object.values(activePlan.agent_envelopes).flatMap(({ sources }) => sources),
  ].some(({ freshness }) => freshness === 'demo')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try {
      localStorage.setItem('wayfarer-theme', theme)
    } catch {
      // Theme still applies for this session when storage is unavailable
    }
  }, [theme])

  // Load saved trips on mount
  useEffect(() => {
    loadSavedTrips()
  }, [])

  async function loadSavedTrips() {
    try {
      const trips = await listTrips()
      setSavedTripsList(trips)
    } catch {
      // Ignore network errors on initial load
    }
  }

  // Handle Natural Language Prompt Parsing
  async function handleParsePrompt() {
    if (!promptInput.trim()) return
    setIsParsing(true)
    setStatusMessage('Analyzing natural-language travel request with AI parser...')
    try {
      const result = await parsePreference(promptInput)
      setParseResult(result)

      if (result.extracted_brief) {
        const b = result.extracted_brief
        if (b.origin) setOrigin(b.origin)
        if (b.destination) setDestination(b.destination)
        if (b.start_date) setStartDate(b.start_date)
        if (b.end_date) setEndDate(b.end_date)
        if (b.travellers_count) setTravellers(b.travellers_count)
        if (b.currency) setCurrency(b.currency)
        if (b.budget) setBudget(b.budget)
        if (b.pace) setPace(b.pace)
        if (b.interests && b.interests.length > 0) setInterests(b.interests)
        setStatusMessage('Parsed request successfully. Review and confirm details below.')
      } else {
        setStatusMessage('Some details need clarification. Review the questions and adjust form.')
      }
    } catch (e: any) {
      setStatusMessage(`AI parser error: ${e.message}. You can fill in the structured fields directly.`)
    } finally {
      setIsParsing(false)
    }
  }

  function toggleInterest(item: string) {
    if (interests.includes(item)) {
      setInterests(interests.filter(i => i !== item))
    } else {
      setInterests([...interests, item])
    }
  }

  function addCustomInterest() {
    if (customInterest.trim() && !interests.includes(customInterest.trim())) {
      setInterests([...interests, customInterest.trim()])
      setCustomInterest('')
    }
  }

  function loadSampleTrip() {
    const start = todayIso(30)
    const end = todayIso(34)
    setPromptInput(`Five days in Rome from Paris, ${start} to ${end}, for two travellers with a budget of EUR 2500. We enjoy museums and local food.`)
    setParseResult(null)
    setEditingTripId(null)
    setOrigin('Paris, France')
    setDestination('Rome, Italy')
    setStartDate(start)
    setEndDate(end)
    setTravellers(2)
    setCurrency('EUR')
    setBudget(2500)
    setPace('balanced')
    setInterests(['Art & Museums', 'Culinary & Food'])
    setStatusMessage('Sample trip loaded. Review the details before creating the brief.')
  }

  // Create brief and initialize trip
  async function handleCreateTripBrief() {
    setIsCreatingTrip(true)
    setStatusMessage(editingTripId ? 'Saving changes to trip brief...' : 'Creating trip brief and initializing workspace...')
    try {
      const payload = {
        origin,
        destination,
        start_date: startDate,
        end_date: endDate,
        travellers_count: travellers,
        currency,
        budget: Number(budget),
        interests,
        pace,
        hard_constraints: ['Preserve provenance links'],
        soft_preferences: ['Central location preferred'],
      }
      const plan = editingTripId ? await updateTrip(editingTripId, payload) : await createTrip(payload)
      setActivePlan(plan)
      setEditingTripId(null)
      setView('workspace')
      setActiveTab('overview')
      setStatusMessage(
        plan.brief.confirmed_by_user
          ? 'No changes to the brief; research results kept.'
          : 'Trip brief saved. Confirm to deploy research agents.'
      )
      loadSavedTrips()
    } catch (e: any) {
      setStatusMessage(`Failed to save trip: ${e.message}`)
    } finally {
      setIsCreatingTrip(false)
    }
  }

  // Confirm brief and execute multi-agent orchestration
  async function handleConfirmAndRun(forceRefresh = false) {
    if (!activePlan) return
    setIsRunningAgents(true)
    setStatusMessage('Deploying specialist research agents in parallel (flights, stays, places)...')
    try {
      // 1. Confirm brief
      await confirmTripBrief(activePlan.trip_id)
      // 2. Run orchestration
      const updatedPlan = await runOrchestration(activePlan.trip_id, forceRefresh)
      setActivePlan(updatedPlan)
      setStatusMessage('Multi-agent research and synthesis completed successfully!')
      loadSavedTrips()
    } catch (e: any) {
      setStatusMessage(`Agent research error: ${e.message}`)
    } finally {
      setIsRunningAgents(false)
    }
  }

  function handleEditBrief() {
    if (!activePlan) return
    const b = activePlan.brief
    setOrigin(b.origin)
    setDestination(b.destination)
    setStartDate(b.start_date)
    setEndDate(b.end_date)
    setTravellers(b.travellers_count)
    setCurrency(b.currency)
    setBudget(b.budget)
    setPace(b.pace)
    setInterests(b.interests)
    setEditingTripId(activePlan.trip_id)
    setView('planner')
    setStatusMessage('Editing this trip. Changing any detail clears its research so it can be re-run.')
  }

  function handleCancelEdit() {
    setEditingTripId(null)
    setView('workspace')
    setStatusMessage(null)
  }

  async function handleSelect(selection: { flight_id?: string; hotel_id?: string }) {
    if (!activePlan) return
    setIsUpdatingSelection(true)
    try {
      const plan = await updateSelection(activePlan.trip_id, selection)
      setActivePlan(plan)
      setStatusMessage('Selection saved. Itinerary and budget recalculated.')
    } catch (e: any) {
      setStatusMessage(`Could not update selection: ${e.message}`)
    } finally {
      setIsUpdatingSelection(false)
    }
  }

  async function handleDeleteTrip(tripId: string) {
    try {
      await deleteTrip(tripId)
      if (activePlan?.trip_id === tripId) {
        setActivePlan(null)
      }
      if (editingTripId === tripId) {
        setEditingTripId(null)
      }
      setStatusMessage('Trip deleted.')
      loadSavedTrips()
    } catch (e: any) {
      setStatusMessage(`Could not delete trip: ${e.message}`)
    } finally {
      setPendingDeleteId(null)
    }
  }

  async function handleLoadTrip(tripId: string) {
    try {
      setStatusMessage(`Loading journey ${tripId}...`)
      const plan = await getTrip(tripId)
      setActivePlan(plan)
      setView('workspace')
      setActiveTab('overview')
      setStatusMessage(null)
    } catch (e: any) {
      setStatusMessage(`Could not load trip: ${e.message}`)
    }
  }

  // Grouped thousands with two decimals, so €1,558.44 reads like €2,500.
  function money(amount: number) {
    return amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  }

  function getCurrencySymbol(curr: Currency) {
    switch (curr) {
      case 'USD': return '$'
      case 'EUR': return '€'
      case 'GBP': return '£'
      case 'INR': return '₹'
      case 'JPY': return '¥'
      default: return curr + ' '
    }
  }

  return (
    <div className="app-shell">
      {/* Sidebar navigation */}
      <aside className={`sidebar ${isMobileMenuOpen ? 'mobile-open' : ''}`} aria-label="Sidebar navigation">
        <div className="sidebar-header">
          <a className="brand" href="#" onClick={() => { setView('planner'); setIsMobileMenuOpen(false); }} aria-label="Wayfarer home">
            <span className="brand-mark"><Compass size={21} strokeWidth={1.8} /></span>
            <span>wayfarer<span className="brand-period">.</span><small>TRAVEL, THOUGHTFULLY PLANNED</small></span>
          </a>
          <button className="mobile-close-btn" onClick={() => setIsMobileMenuOpen(false)} aria-label="Close menu">
            <X size={20} />
          </button>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="nav-list" aria-label="Main navigation">
          <button 
            className={`nav-item-btn ${view === 'planner' ? 'active' : ''}`} 
            onClick={() => { setView('planner'); setIsMobileMenuOpen(false); }}
          >
            <Compass size={17} /> New Trip Brief
          </button>
          {activePlan && (
            <button 
              className={`nav-item-btn ${view === 'workspace' ? 'active' : ''}`} 
              onClick={() => { setView('workspace'); setIsMobileMenuOpen(false); }}
            >
              <Layers size={17} /> Active Workspace
            </button>
          )}
          <button 
            className={`nav-item-btn ${view === 'saved' ? 'active' : ''}`} 
            onClick={() => { setView('saved'); setIsMobileMenuOpen(false); }}
          >
            <MapPin size={17} /> Saved Journeys <span className="nav-count">{savedTripsList.length}</span>
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <div className="note-icon"><ShieldCheck size={18} /></div>
            <strong>Research you can trust</strong>
            <p>Every option carries timestamps, provider tags, and provenance links. V1 plans and estimates without booking.</p>
          </div>
          <div className="profile-row">
            <div className="avatar">W</div>
            <div><strong>Field Explorer</strong><small>Multi-Agent Workspace</small></div>
            <span className="online-dot" />
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        {/* Topbar */}
        <header className="topbar">
          <div className="topbar-left">
            <button 
              className="icon-button mobile-menu-toggle" 
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)} 
              aria-label="Toggle navigation menu"
            >
              <Menu size={19} />
            </button>
            <div className="mobile-brand"><Compass size={20} /> wayfarer.</div>
            <div className="breadcrumb">
              <span>Field Journal</span>
              <ChevronRight size={14} />
              <strong>{view === 'planner' ? 'Trip Intake' : (view === 'workspace' ? `${activePlan?.brief.destination || 'Workspace'}` : 'Saved Journeys')}</strong>
            </div>
          </div>

          <div className="top-actions">
            <span className="preview-label"><span /> DEMO & LIVE ADAPTERS</span>
            <button 
              className="icon-button theme-button" 
              onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')} 
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
              title="Toggle theme"
            >
              {theme === 'light' ? <Moon size={17} /> : <Sun size={17} />}
            </button>
            <button className="avatar small-avatar" aria-label="Profile">W</button>
          </div>
        </header>

        {/* Global status banner */}
        {statusMessage && (
          <div className="status-toast" role="status" aria-live="polite">
            <Info size={16} />
            <span>{statusMessage}</span>
            <button onClick={() => setStatusMessage(null)} aria-label="Dismiss message"><X size={14} /></button>
          </div>
        )}

        <div className="page-wrap">
          {/* VIEW 1: PLANNER & INTAKE */}
          {view === 'planner' && (
            <div className="intake-container">
              <section className="welcome-row">
                <div>
                  <h1>Plan your next journey<br /><em>with quiet confidence.</em></h1>
                  <p className="welcome-copy">
                    Describe your ideal escape in natural language. Our specialized agents extract your preferences, 
                    search flight routes and accommodations with honest provenance, schedule your days, and balance your budget.
                  </p>
                </div>
                <div className="welcome-art" aria-hidden="true">
                  <div className="sun-disc" />
                  <div className="art-hill hill-back" />
                  <div className="art-hill hill-front" />
                  <div className="art-route"><span /><span /><span /></div>
                  <div className="art-stamp">FIELD<br />NOTE</div>
                </div>
              </section>

              {/* Natural Language Prompt Intake */}
              <div className="panel prompt-box-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Tell us what you have in mind</h2>
                  </div>
                  <span className="step-pill">AI ASSISTED</span>
                </div>
                <p className="panel-intro">Enter your travel idea in plain English. The intake agent will extract locations, dates, travellers, and constraints.</p>
                
                <div className="prompt-input-group">
                  <textarea
                    className="prompt-textarea"
                    placeholder="e.g., We want an 8-day trip from London to Kyoto around April 10 to 18, 2027. We love traditional temples, tea ceremonies, and local food tours. Target budget is $4,500 for a couple."
                    value={promptInput}
                    onChange={(e) => setPromptInput(e.target.value)}
                    rows={3}
                  />
                  <div className="prompt-actions">
                    <button 
                      className="secondary-button" 
                      onClick={loadSampleTrip}
                      disabled={isParsing}
                    >
                      Try: 5 days in Rome from Paris
                    </button>
                    <button 
                      className="primary-button-inline" 
                      disabled={isParsing || !promptInput.trim()}
                      onClick={handleParsePrompt}
                    >
                      {isParsing ? <RefreshCw size={16} className="spin" /> : <Sparkles size={16} />}
                      {isParsing ? 'Analyzing request...' : 'Parse with AI'}
                    </button>
                  </div>
                </div>

                {/* Ambiguities / Clarifying Questions Display */}
                {parseResult && (
                  <div className="parse-insights">
                    {parseResult.clarifying_questions.length > 0 && (
                      <div className="clarification-callout">
                        <div className="callout-title"><AlertTriangle size={15} /> Clarifications to consider:</div>
                        <ul>
                          {parseResult.clarifying_questions.map((q, idx) => (
                            <li key={idx}>{q}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {parseResult.assumptions_made.length > 0 && (
                      <div className="assumptions-callout">
                        <div className="callout-title"><Info size={15} /> Assumptions applied:</div>
                        <ul>
                          {parseResult.assumptions_made.map((a, idx) => (
                            <li key={idx}>{a}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Structured Fields & Form */}
              <form className="panel structured-form-panel" onSubmit={(event) => {
                event.preventDefault()
                void handleCreateTripBrief()
              }}>
                <div className="panel-heading">
                  <div>
                    <h2>Review and customize details</h2>
                  </div>
                  <span className="step-pill">EDITABLE BRIEF</span>
                </div>
                <p className="panel-intro">Verify the extracted variables. You will confirm the complete brief before research begins.</p>

                <div className="form-grid">
                  <div className="field">
                    <label htmlFor="field-from"><span>DEPARTURE ORIGIN</span></label>
                    <div className="input-wrap">
                      <Plane size={16} />
                      <input id="field-from" value={origin} onChange={(e) => setOrigin(e.target.value)} required />
                    </div>
                  </div>

                  <div className="field">
                    <label htmlFor="field-dest"><span>DESTINATION</span></label>
                    <div className="input-wrap">
                      <MapPin size={16} />
                      <input id="field-dest" value={destination} onChange={(e) => setDestination(e.target.value)} required />
                    </div>
                  </div>

                  <div className="field">
                    <label htmlFor="field-start"><span>DEPARTURE DATE</span></label>
                    <div className="input-wrap">
                      <CalendarDays size={16} />
                      <input id="field-start" type="date" value={startDate} min={todayIso()} onChange={(e) => setStartDate(e.target.value)} required />
                    </div>
                  </div>

                  <div className="field">
                    <label htmlFor="field-end"><span>RETURN DATE</span></label>
                    <div className="input-wrap">
                      <CalendarDays size={16} />
                      <input id="field-end" type="date" value={endDate} min={startDate || todayIso()} onChange={(e) => setEndDate(e.target.value)} required />
                    </div>
                  </div>

                  <div className="field">
                    <label id="label-travellers" htmlFor="field-travellers"><span>TRAVELLERS COUNT</span></label>
                    <Listbox
                      id="field-travellers"
                      labelledBy="label-travellers"
                      icon={<Compass size={16} />}
                      value={travellers}
                      onChange={setTravellers}
                      options={[
                        { value: 1, label: '1 traveller', hint: 'Solo' },
                        { value: 2, label: '2 travellers', hint: 'Couple' },
                        { value: 3, label: '3 travellers' },
                        { value: 4, label: '4 travellers', hint: 'Family' },
                        { value: 5, label: '5+ travellers', hint: 'Group' },
                      ]}
                    />
                  </div>

                  <div className="field">
                    <label id="label-pace" htmlFor="field-pace"><span>TRAVEL PACE</span></label>
                    <Listbox<TravelPace>
                      id="field-pace"
                      labelledBy="label-pace"
                      icon={<Clock size={16} />}
                      value={pace}
                      onChange={setPace}
                      options={[
                        { value: 'relaxed', label: 'Relaxed', hint: '1–2 activities a day' },
                        { value: 'balanced', label: 'Balanced', hint: '2–3 activities a day' },
                        { value: 'fast', label: 'Fast-paced', hint: '3–4 activities a day' },
                      ]}
                    />
                  </div>

                  <div className="field">
                    <label id="label-currency" htmlFor="field-currency"><span>BUDGET CURRENCY</span></label>
                    <Listbox<Currency>
                      id="field-currency"
                      labelledBy="label-currency"
                      icon={<Tag size={16} />}
                      value={currency}
                      onChange={setCurrency}
                      options={[
                        { value: 'USD', label: 'USD', hint: 'US dollar · $' },
                        { value: 'EUR', label: 'EUR', hint: 'Euro · €' },
                        { value: 'GBP', label: 'GBP', hint: 'Pound sterling · £' },
                        { value: 'INR', label: 'INR', hint: 'Indian rupee · ₹' },
                        { value: 'JPY', label: 'JPY', hint: 'Japanese yen · ¥' },
                        { value: 'AUD', label: 'AUD', hint: 'Australian dollar · $' },
                        { value: 'CAD', label: 'CAD', hint: 'Canadian dollar · $' },
                        { value: 'SGD', label: 'SGD', hint: 'Singapore dollar · $' },
                      ]}
                    />
                  </div>

                  <div className="field">
                    <label htmlFor="field-budget"><span>TARGET TOTAL BUDGET</span></label>
                    <div className="input-wrap">
                      <Wallet size={16} />
                      <input id="field-budget" type="number" min={100} step={50} value={budget} onChange={(e) => setBudget(Number(e.target.value))} required />
                    </div>
                  </div>

                  {/* Interests Chip Selector */}
                  <div className="field full-field">
                    <label><span>INTERESTS & PASSIONS</span></label>
                    <div className="chip-cloud">
                      {DEFAULT_INTEREST_SUGGESTIONS.map((item) => {
                        const active = interests.includes(item)
                        return (
                          <button
                            key={item}
                            type="button"
                            className={`interest-chip ${active ? 'chip-active' : ''}`}
                            onClick={() => toggleInterest(item)}
                          >
                            {active ? <Check size={12} /> : null}
                            {item}
                          </button>
                        )
                      })}
                    </div>
                    <div className="custom-interest-row">
                      <input 
                        placeholder="Add another interest (e.g. Pottery, Cycling)..."
                        value={customInterest}
                        onChange={(e) => setCustomInterest(e.target.value)}
                        onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addCustomInterest(); } }}
                      />
                      <button type="button" className="chip-add-btn" onClick={addCustomInterest}>Add</button>
                    </div>
                  </div>
                </div>

                <div className="form-submit-row">
                  <button 
                    className="primary-button" 
                    type="submit"
                    disabled={isCreatingTrip}
                  >
                    {isCreatingTrip
                      ? (editingTripId ? 'Saving changes...' : 'Initializing workspace...')
                      : (editingTripId ? 'Save changes to this trip' : 'Create trip brief & proceed to workspace')}
                    <ArrowUpRight size={17} />
                  </button>
                  {editingTripId && (
                    <button type="button" className="text-action-btn" onClick={handleCancelEdit}>
                      Cancel editing
                    </button>
                  )}
                  <p className="form-footnote">
                    <ShieldCheck size={14} /> Research and planning only. Never executes bookings or payments.
                  </p>
                </div>
              </form>
            </div>
          )}

          {/* VIEW 2: ACTIVE WORKSPACE */}
          {view === 'workspace' && activePlan && (
            <div className="workspace-container">
              {/* Workspace Header */}
              <div className="workspace-hero">
                <div className="hero-content">
                  <h2>{activePlan.brief.origin} → {activePlan.brief.destination}</h2>
                  <div className="trip-meta-bar">
                    <span><CalendarDays size={14} /> {activePlan.brief.start_date} to {activePlan.brief.end_date}</span>
                    <span><Compass size={14} /> {activePlan.brief.travellers_count} {activePlan.brief.travellers_count === 1 ? 'traveller' : 'travellers'}</span>
                    <span><Clock size={14} /> {activePlan.brief.pace} pace</span>
                    <span><Wallet size={14} /> Target: {getCurrencySymbol(activePlan.brief.currency)}{activePlan.brief.budget.toLocaleString()}</span>
                  </div>
                </div>

                <div className="hero-actions">
                  {!activePlan.brief.confirmed_by_user ? (
                    <button 
                      className="confirm-button" 
                      onClick={() => void handleConfirmAndRun()}
                      disabled={isRunningAgents}
                    >
                      {isRunningAgents ? <RefreshCw size={17} className="spin" /> : <CircleCheck size={17} />}
                      {isRunningAgents ? 'Agents researching...' : 'Confirm brief & launch agents'}
                    </button>
                  ) : (
                    <button 
                      className="secondary-action-btn" 
                      onClick={() => void handleConfirmAndRun()}
                      disabled={isRunningAgents}
                    >
                      <RotateCcw size={15} />
                      {isRunningAgents ? 'Re-running...' : 'Re-run research'}
                    </button>
                  )}
                  {activePlan.brief.confirmed_by_user && (
                    <button className="text-action-btn" onClick={() => void handleConfirmAndRun(true)} disabled={isRunningAgents}>
                      Refresh live prices
                    </button>
                  )}
                  <button className="text-action-btn" onClick={handleEditBrief}>Edit brief</button>
                </div>
              </div>

              {hasDemoData && (
                <section className="gate-notice-panel" aria-label="Demo data">
                  <AlertTriangle size={24} aria-hidden="true" />
                  <strong>Demo data &mdash; prices are placeholders only for results marked Demo</strong>
                </section>
              )}

              {/* Gating Notice if unconfirmed */}
              {!activePlan.brief.confirmed_by_user && (
                <div className="gate-notice-panel">
                  <div className="gate-icon"><ShieldCheck size={28} /></div>
                  <div className="gate-text">
                    <strong>User confirmation required before research</strong>
                    <p>
                      In adherence to Wayfarer's data integrity rules, external provider queries and agent synthesis 
                      only execute after you review the brief. Click <em>"Confirm brief & launch agents"</em> above to commence parallel research.
                    </p>
                  </div>
                </div>
              )}

              {/* Multi-Agent Live Status Panel */}
              <div className="panel agent-hub-panel">
                <div className="panel-heading">
                  <div>
                    <h3>Specialist Research Team</h3>
                  </div>
                  <span className="step-pill">
                    {activePlan.brief.confirmed_by_user ? 'ORCHESTRATED' : 'STANDBY'}
                  </span>
                </div>

                <div className="agent-status-grid">
                  <div className="agent-status-card">
                    <div className="agent-status-icon"><Compass size={18} /></div>
                    <div className="agent-status-info">
                      <strong>Preference Analyst</strong>
                      <small>{activePlan.brief.confirmed_by_user ? 'Brief confirmed' : 'Awaiting confirmation'}</small>
                    </div>
                    <span className={`status-tag ${activePlan.brief.confirmed_by_user ? 'tag-success' : 'tag-pending'}`}>
                      {activePlan.brief.confirmed_by_user ? 'Confirmed' : 'Pending'}
                    </span>
                  </div>

                  <div className="agent-status-card">
                    <div className="agent-status-icon"><Plane size={18} /></div>
                    <div className="agent-status-info">
                      <strong>Flight Researcher</strong>
                      <small>
                        {activePlan.agent_envelopes['flights'] 
                          ? agentFreshnessLabel(activePlan.agent_envelopes['flights'])
                          : 'Awaiting launch'}
                      </small>
                    </div>
                    <span className={`status-tag ${activePlan.flight_options.length > 0 ? 'tag-success' : 'tag-idle'}`}>
                      {activePlan.flight_options.length > 0 ? `${activePlan.flight_options.length} options` : 'Idle'}
                    </span>
                  </div>

                  <div className="agent-status-card">
                    <div className="agent-status-icon"><Hotel size={18} /></div>
                    <div className="agent-status-info">
                      <strong>Stay Researcher</strong>
                      <small>
                        {activePlan.agent_envelopes['hotels'] 
                          ? agentFreshnessLabel(activePlan.agent_envelopes['hotels'])
                          : 'Awaiting launch'}
                      </small>
                    </div>
                    <span className={`status-tag ${activePlan.hotel_options.length > 0 ? 'tag-success' : 'tag-idle'}`}>
                      {activePlan.hotel_options.length > 0 ? `${activePlan.hotel_options.length} stays` : 'Idle'}
                    </span>
                  </div>

                  <div className="agent-status-card">
                    <div className="agent-status-icon"><MapPin size={18} /></div>
                    <div className="agent-status-info">
                      <strong>Local Explorer</strong>
                      <small>
                        {activePlan.agent_envelopes['activities'] 
                          ? agentFreshnessLabel(activePlan.agent_envelopes['activities'])
                          : 'Awaiting launch'}
                      </small>
                    </div>
                    <span className={`status-tag ${activePlan.activity_options.length > 0 ? 'tag-success' : 'tag-idle'}`}>
                      {activePlan.activity_options.length > 0 ? `${activePlan.activity_options.length} places` : 'Idle'}
                    </span>
                  </div>

                  <div className="agent-status-card">
                    <div className="agent-status-icon"><Wallet size={18} /></div>
                    <div className="agent-status-info">
                      <strong>Budget Analyst</strong>
                      <small>Deterministic code calculation</small>
                    </div>
                    <span className={`status-tag ${activePlan.budget ? 'tag-success' : 'tag-idle'}`}>
                      {activePlan.budget ? (activePlan.budget.is_within_budget ? 'In Budget' : 'Deficit') : 'Idle'}
                    </span>
                  </div>
                </div>

                {/* Provider notes: test modes, excluded currencies, missing data */}
                {Object.values(activePlan.agent_envelopes).some((env) => env.warnings.length > 0) && (
                  <div className="validation-bar">
                    <AlertTriangle size={15} />
                    <div>
                      <strong>Provider notes</strong>
                      <ul className="note-list">
                        {Array.from(new Set(Object.values(activePlan.agent_envelopes).flatMap((env) => env.warnings))).map((w) => (
                          <li key={w}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}

                {/* Validation Warnings if any */}
                {activePlan.validation_warnings.length > 0 && (
                  <div className="validation-bar">
                    <AlertTriangle size={15} />
                    <div>
                      <strong>Validation notes</strong>
                      <ul className="note-list">
                        {activePlan.validation_warnings.map((w) => <li key={w}>{w}</li>)}
                      </ul>
                    </div>
                  </div>
                )}
              </div>

              {/* Workspace Navigation Tabs */}
              <div className="workspace-nav-tabs">
                <button className={`tab-button ${activeTab === 'overview' ? 'active' : ''}`} onClick={() => setActiveTab('overview')}>Overview</button>
                <button className={`tab-button ${activeTab === 'flights' ? 'active' : ''}`} onClick={() => setActiveTab('flights')}>Flights ({activePlan.flight_options.length})</button>
                <button className={`tab-button ${activeTab === 'hotels' ? 'active' : ''}`} onClick={() => setActiveTab('hotels')}>Accommodations ({activePlan.hotel_options.length})</button>
                <button className={`tab-button ${activeTab === 'activities' ? 'active' : ''}`} onClick={() => setActiveTab('activities')}>Activities ({activePlan.activity_options.length})</button>
                <button className={`tab-button ${activeTab === 'itinerary' ? 'active' : ''}`} onClick={() => setActiveTab('itinerary')}>Daily Itinerary ({activePlan.itinerary?.days.length || 0} days)</button>
                <button className={`tab-button ${activeTab === 'budget' ? 'active' : ''}`} onClick={() => setActiveTab('budget')}>Budget Engine</button>
              </div>

              {/* TAB 1: OVERVIEW */}
              {activeTab === 'overview' && (
                <div className="tab-pane overview-pane">
                  <div className="overview-grid">
                    {/* Selected Flight Card */}
                    <div className="panel item-card">
                      <div className="card-top">
                        <span className="card-kicker"><Plane size={14} /> FLIGHT SELECTION</span>
                        {activePlan.selected_flights[0] && (
                          <span className={`freshness-badge badge-${activePlan.selected_flights[0].source.freshness}`}>
                            {activePlan.selected_flights[0].source.freshness}
                          </span>
                        )}
                      </div>
                      {activePlan.selected_flights[0] ? (
                        <div className="card-body">
                          <h4>{activePlan.selected_flights[0].airline} ({activePlan.selected_flights[0].flight_number})</h4>
                          <p className="route-detail">
                            {activePlan.selected_flights[0].departure_airport} → {activePlan.selected_flights[0].arrival_airport}
                          </p>
                          <div className="meta-pair">
                            <span>Duration: {Math.floor(activePlan.selected_flights[0].duration_minutes / 60)}h {activePlan.selected_flights[0].duration_minutes % 60}m ({activePlan.selected_flights[0].stops === 0 ? 'Non-stop' : `${activePlan.selected_flights[0].stops} stop`})</span>
                            <span className="price-tag">{getCurrencySymbol(activePlan.brief.currency)}{money(activePlan.selected_flights[0].price)}</span>
                          </div>
                          <div className="card-foot">
                            <small className="provenance-link">
                              <SourceLink source={activePlan.selected_flights[0].source} detail={new Date(activePlan.selected_flights[0].source.retrieved_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} />
                            </small>
                          </div>
                        </div>
                      ) : (
                        <p className="empty-slot-text">No flights researched yet. Run research to compare options.</p>
                      )}
                    </div>

                    {/* Selected Hotel Card */}
                    <div className="panel item-card">
                      <div className="card-top">
                        <span className="card-kicker"><Hotel size={14} /> ACCOMMODATION SELECTION</span>
                        {activePlan.selected_hotel && (
                          <span className={`freshness-badge badge-${activePlan.selected_hotel.source.freshness}`}>
                            {activePlan.selected_hotel.source.freshness}
                          </span>
                        )}
                      </div>
                      {activePlan.selected_hotel ? (
                        <div className="card-body">
                          <h4>{activePlan.selected_hotel.name}</h4>
                          <p className="route-detail">{activePlan.selected_hotel.location}</p>
                          <div className="meta-pair">
                            <span>{activePlan.selected_hotel.rating ? `★ ${activePlan.selected_hotel.rating}` : 'Unrated'} · {activePlan.selected_hotel.nights} nights</span>
                            <span className="price-tag">{getCurrencySymbol(activePlan.brief.currency)}{money(activePlan.selected_hotel.total_price)}</span>
                          </div>
                          <div className="card-foot">
                            <small className="provenance-link">
                              <SourceLink source={activePlan.selected_hotel.source} detail={activePlan.selected_hotel.cancellation_policy} />
                            </small>
                          </div>
                        </div>
                      ) : (
                        <p className="empty-slot-text">No accommodation researched yet. Run research to discover places to stay.</p>
                      )}
                    </div>

                    {/* Budget Overview Widget */}
                    <div className="panel item-card full-card">
                      <div className="card-top">
                        <span className="card-kicker"><Wallet size={14} /> FINANCIAL RECONCILIATION</span>
                        <span className="step-pill">DETERMINISTIC CODE ARITHMETIC</span>
                      </div>
                      {activePlan.budget ? (
                        <div className="budget-widget">
                          <div className="budget-kpis">
                            <div>
                              <small>TOTAL BUDGET</small>
                              <strong>{getCurrencySymbol(activePlan.brief.currency)}{activePlan.budget.total_budget.toLocaleString()}</strong>
                            </div>
                            <div>
                              <small>ESTIMATED EXPENDITURE</small>
                              <strong>{getCurrencySymbol(activePlan.brief.currency)}{money(activePlan.budget.total_estimated_cost)}</strong>
                            </div>
                            <div>
                              <small>BALANCE VARIANCE</small>
                              <strong className={activePlan.budget.remaining_balance >= 0 ? 'surplus' : 'deficit'}>
                                {activePlan.budget.remaining_balance >= 0 ? '+' : '-'}
                                {getCurrencySymbol(activePlan.brief.currency)}{money(Math.abs(activePlan.budget.remaining_balance))}
                              </strong>
                            </div>
                          </div>

                          <div className="progress-track">
                            <div 
                              className="progress-fill" 
                              style={{ width: `${Math.min(100, (activePlan.budget.total_estimated_cost / activePlan.budget.total_budget) * 100)}%` }}
                            />
                          </div>

                          <div className="trade-off-list">
                            <strong>Budget Analyst Trade-off Observations:</strong>
                            <ul>
                              {activePlan.budget.trade_off_suggestions.map((s, idx) => (
                                <li key={idx}>{s}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      ) : (
                        <p className="empty-slot-text">Budget calculations will update automatically once research completes.</p>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 2: FLIGHTS */}
              {activeTab === 'flights' && (
                <div className="tab-pane">
                  <div className="pane-header">
                    <div>
                      <h3>Flight Options ({activePlan.flight_options.length})</h3>
                      <p>Sourced and normalized options. Price is transparent and guaranteed free of LLM hallucinations.</p>
                    </div>
                  </div>
                  <div className="options-grid">
                    {activePlan.flight_options.map((flight) => {
                      const isSelected = activePlan.selected_flights.some(f => f.id === flight.id)
                      return (
                        <div key={flight.id} className={`panel option-card ${isSelected ? 'selected-card' : ''}`}>
                          <div className="card-header-row">
                            <div className="airline-block">
                              <strong>{flight.airline}</strong>
                              <small>{flight.flight_number} · {flight.cabin_class}</small>
                            </div>
                            <span className={`freshness-badge badge-${flight.source.freshness}`}>{flight.source.freshness}</span>
                          </div>

                          <div className="flight-timing-row">
                            <div className="time-point">
                              <span className="time">{new Date(flight.departure_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                              <span className="code">{flight.departure_airport}</span>
                            </div>
                            <div className="duration-line">
                              <span>{Math.floor(flight.duration_minutes / 60)}h {flight.duration_minutes % 60}m</span>
                              <div className="line" />
                              <span className="stops">{flight.stops === 0 ? 'Non-stop' : `${flight.stops} stop`}</span>
                            </div>
                            <div className="time-point">
                              <span className="time">{new Date(flight.arrival_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                              <span className="code">{flight.arrival_airport}</span>
                            </div>
                          </div>

                          <div className="card-footer-row">
                            <div className="price-block">
                              <span className="price">{getCurrencySymbol(flight.currency)}{money(flight.price)}</span>
                              <small>Total for {activePlan.brief.travellers_count} travellers</small>
                            </div>
                            <button 
                              className={`select-btn ${isSelected ? 'is-selected' : ''}`}
                              onClick={() => handleSelect({ flight_id: flight.id })}
                              disabled={isSelected || isUpdatingSelection}
                            >
                              {isSelected ? <Check size={14} /> : null}
                              {isSelected ? 'Selected' : 'Select flight'}
                            </button>
                          </div>
                          <div className="provenance-foot">
                            <small>Source: <SourceLink source={flight.source} /></small>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}

              {/* TAB 3: ACCOMMODATIONS */}
              {activeTab === 'hotels' && (
                <div className="tab-pane">
                  <div className="pane-header">
                    <div>
                      <h3>Accommodations ({activePlan.hotel_options.length})</h3>
                      <p>Nightly and total prices calculated accurately across {activePlan.brief.start_date} to {activePlan.brief.end_date}.</p>
                    </div>
                  </div>
                  <div className="options-grid">
                    {activePlan.hotel_options.map((hotel) => {
                      const isSelected = activePlan.selected_hotel?.id === hotel.id
                      return (
                        <div key={hotel.id} className={`panel option-card ${isSelected ? 'selected-card' : ''}`}>
                          <div className="card-header-row">
                            <div>
                              <h4>{hotel.name}</h4>
                              <p className="route-detail">{hotel.location}</p>
                            </div>
                            <span className={`freshness-badge badge-${hotel.source.freshness}`}>{hotel.source.freshness}</span>
                          </div>

                          <div className="hotel-meta">
                            <span className="rating">{hotel.rating ? `★ ${hotel.rating}` : 'Unrated'}</span>
                            <span>{hotel.nights} Nights</span>
                            <span>{getCurrencySymbol(hotel.currency)}{money(hotel.price_per_night)} / night</span>
                          </div>

                          <div className="amenities-row">
                            {hotel.amenities.map((am, i) => (
                              <span key={i} className="amenity-tag">{am}</span>
                            ))}
                          </div>

                          <p className="cancel-policy"><ShieldCheck size={13} /> {hotel.cancellation_policy}</p>

                          <div className="card-footer-row">
                            <div className="price-block">
                              <span className="price">{getCurrencySymbol(hotel.currency)}{money(hotel.total_price)}</span>
                              <small>Full stay total</small>
                            </div>
                            <button 
                              className={`select-btn ${isSelected ? 'is-selected' : ''}`}
                              onClick={() => handleSelect({ hotel_id: hotel.id })}
                              disabled={isSelected || isUpdatingSelection}
                            >
                              {isSelected ? <Check size={14} /> : null}
                              {isSelected ? 'Selected' : 'Select hotel'}
                            </button>
                          </div>
                          <div className="provenance-foot">
                            <small>Provider: <SourceLink source={hotel.source} detail={new Date(hotel.source.retrieved_at).toLocaleTimeString()} /></small>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}

              {/* TAB 4: ACTIVITIES */}
              {activeTab === 'activities' && (
                <div className="tab-pane">
                  <div className="pane-header">
                    <div>
                      <h3>Curated Experiences & Sights ({activePlan.activity_options.length})</h3>
                      <p>Matched against your interests and travel pace. Unknown fees are never fabricated.</p>
                    </div>
                  </div>
                  <div className="activities-grid">
                    {activePlan.activity_options.map((act) => (
                      <div key={act.id} className="panel activity-card">
                        <div className="act-header">
                          <span className="category-pill">{act.category}</span>
                          <span className={`freshness-badge badge-${act.source.freshness}`}>{act.source.freshness}</span>
                        </div>
                        <h4>{act.title}</h4>
                        <p className="act-desc">{act.description}</p>
                        <div className="act-meta">
                          <span><Clock size={13} /> ~{act.estimated_duration_minutes} mins</span>
                          <span><MapPin size={13} /> {act.location}</span>
                          <strong className="act-cost">
                            {act.cost_known === false ? 'Price not listed' : act.cost > 0 ? `${getCurrencySymbol(act.currency)}${money(act.cost)}` : 'Free Admission'}
                          </strong>
                        </div>
                        <div className="act-tags">
                          {act.tags.map((t, idx) => (
                            <span key={idx}>#{t}</span>
                          ))}
                        </div>
                        <div className="provenance-foot">
                          <small>Source: <SourceLink source={act.source} /></small>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* TAB 5: DAY-BY-DAY ITINERARY */}
              {activeTab === 'itinerary' && (
                <div className="tab-pane itinerary-pane">
                  <div className="pane-header">
                    <div>
                      <h3>Day-by-Day Expedition Schedule</h3>
                      <p>{activePlan.itinerary?.pacing_notes || 'Carefully paced day-by-day plan.'}</p>
                    </div>
                  </div>

                  {activePlan.itinerary?.days && activePlan.itinerary.days.length > 0 ? (
                    <div className="itinerary-timeline">
                      {activePlan.itinerary.days.map((day) => (
                        <div key={day.day_number} className="panel itinerary-day-card">
                          <div className="day-header">
                            <div>
                              <span className="day-badge">DAY {day.day_number}</span>
                              <span className="day-date">{day.date}</span>
                              <h4>{day.title}</h4>
                            </div>
                            <span className="daily-cost">Est. day spend: {getCurrencySymbol(activePlan.brief.currency)}{money(day.daily_cost)}</span>
                          </div>

                          <div className="slots-timeline">
                            {day.slots.map((slot, sIdx) => (
                              <div key={sIdx} className="slot-item">
                                <div className="slot-bullet" />
                                <div className="slot-content">
                                  <div className="slot-top">
                                    <span className="slot-window">{slot.time_window.toUpperCase()}</span>
                                    {slot.estimated_cost > 0 && (
                                      <span className="slot-cost">{getCurrencySymbol(activePlan.brief.currency)}{money(slot.estimated_cost)}</span>
                                    )}
                                  </div>
                                  <strong>{slot.title}</strong>
                                  <p>{slot.description}</p>
                                  {slot.transfer_notes && (
                                    <small className="transfer-hint">
                                      <Compass size={12} /> {slot.transfer_notes}
                                    </small>
                                  )}
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="empty-slot-text">Itinerary will be generated once agents run.</p>
                  )}
                </div>
              )}

              {/* TAB 6: BUDGET ENGINE */}
              {activeTab === 'budget' && (
                <div className="tab-pane budget-pane">
                  <div className="pane-header">
                    <div>
                      <h3>Deterministic Budget Breakdown</h3>
                      <p>Audited by the deterministic engine using decimal arithmetic. No LLM hallucinations.</p>
                    </div>
                  </div>

                  {activePlan.budget ? (
                    <div className="budget-full-view">
                      <div className="budget-table-wrap panel">
                        <table className="budget-table">
                          <thead>
                            <tr>
                              <th>Category</th>
                              <th>Item & Description</th>
                              <th>Nature</th>
                              <th style={{ textAlign: 'right' }}>Amount</th>
                            </tr>
                          </thead>
                          <tbody>
                            {activePlan.budget.items.map((item, i) => (
                              <tr key={i}>
                                <td><span className="category-pill">{item.category}</span></td>
                                <td>{item.description}</td>
                                <td>
                                  <span className={item.is_estimated ? 'type-estimated' : 'type-confirmed'}>
                                    {item.is_estimated ? 'Estimated' : 'Confirmed'}
                                  </span>
                                </td>
                                <td style={{ textAlign: 'right', fontWeight: 600 }}>
                                  {getCurrencySymbol(item.currency)}{money(item.amount)}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                          <tfoot>
                            <tr>
                              <td colSpan={3}><strong>Subtotal & Contingency Allowance</strong></td>
                              <td style={{ textAlign: 'right', fontWeight: 700 }}>
                                {getCurrencySymbol(activePlan.budget.currency)}{money(activePlan.budget.total_estimated_cost)}
                              </td>
                            </tr>
                            <tr>
                              <td colSpan={3}>Target Trip Budget</td>
                              <td style={{ textAlign: 'right' }}>
                                {getCurrencySymbol(activePlan.budget.currency)}{money(activePlan.budget.total_budget)}
                              </td>
                            </tr>
                            <tr className={activePlan.budget.remaining_balance >= 0 ? 'surplus-row' : 'deficit-row'}>
                              <td colSpan={3}><strong>Net Variance (Remaining Balance)</strong></td>
                              <td style={{ textAlign: 'right', fontWeight: 700 }}>
                                {activePlan.budget.remaining_balance >= 0 ? '+' : ''}
                                {getCurrencySymbol(activePlan.budget.currency)}{money(activePlan.budget.remaining_balance)}
                              </td>
                            </tr>
                          </tfoot>
                        </table>
                      </div>

                      <div className="panel trade-offs-card">
                        <h4>Budget Analyst Trade-off Observations</h4>
                        <ul>
                          {activePlan.budget.trade_off_suggestions.map((s, idx) => (
                            <li key={idx}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ) : (
                    <p className="empty-slot-text">Budget details will appear here once agents are launched.</p>
                  )}
                </div>
              )}
            </div>
          )}

          {/* VIEW 3: SAVED JOURNEYS */}
          {view === 'saved' && (
            <div className="saved-container">
              <div className="pane-header">
                <div>
                  <h2>Your Planned Expeditions</h2>
                </div>
                <button className="primary-button-inline" onClick={() => setView('planner')}>
                  <Compass size={16} /> Plan New Expedition
                </button>
              </div>

              {savedTripsList.length === 0 ? (
                <div className="panel empty-state">
                  <MapPin size={32} />
                  <h3>No saved journeys yet</h3>
                  <p>When you draft and research trips, they will automatically be preserved in your database archive.</p>
                  <button className="primary-button" onClick={() => setView('planner')}>Start a new trip brief</button>
                </div>
              ) : (
                <div className="saved-grid">
                  {savedTripsList.map((t) => (
                    <div key={t.id} className="panel saved-card">
                      <div className="saved-card-top">
                        <span className="destination-title">{t.destination}</span>
                        <span className="status-tag tag-success">{t.status}</span>
                      </div>
                      <p className="saved-route">{t.origin} → {t.destination}</p>
                      <div className="saved-dates">
                        <CalendarDays size={14} /> {t.start_date} to {t.end_date}
                      </div>
                      <div className="saved-card-bottom">
                        <span className="saved-budget">
                          {t.currency} {Number(t.budget).toLocaleString()}
                        </span>
                        <div className="saved-card-actions">
                          {pendingDeleteId === t.id ? (
                            <>
                              <button className="danger-button-sm" onClick={() => handleDeleteTrip(t.id)}>
                                Confirm delete
                              </button>
                              <button className="text-action-btn" onClick={() => setPendingDeleteId(null)}>
                                Keep
                              </button>
                            </>
                          ) : (
                            <button
                              className="icon-button-sm"
                              onClick={() => setPendingDeleteId(t.id)}
                              aria-label={`Delete trip to ${t.destination}`}
                              title="Delete trip"
                            >
                              <Trash2 size={14} />
                            </button>
                          )}
                          <button className="secondary-button-sm" onClick={() => handleLoadTrip(t.id)}>
                            Open Workspace <ChevronRight size={14} />
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}
