// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import App from './App'
import { confirmTripBrief, createTrip, listTrips, runOrchestration } from './api'
import type { BudgetSummary, TripPlan } from './types'

vi.mock('./api', () => ({
  confirmTripBrief: vi.fn(), createTrip: vi.fn(), listTrips: vi.fn(), runOrchestration: vi.fn(),
}))

const budget: BudgetSummary = {
  total_budget: 4500, currency: 'USD', flight_cost: 1200, hotel_cost: 1800,
  activities_cost: 0, contingency_allowance: 300, total_estimated_cost: 3300,
  remaining_balance: 1200, is_within_budget: true,
  items: [
    { category: 'Flights', description: 'Return flights', amount: 1200, currency: 'USD', is_estimated: false },
    { category: 'Stay', description: 'Accommodation', amount: 1800, currency: 'USD', is_estimated: true },
  ],
  trade_off_suggestions: ['Compare flexible fares.'],
}

function plan(summary?: BudgetSummary): TripPlan {
  return {
    trip_id: 'test-trip',
    brief: {
      id: 'test-brief', origin: 'London, UK', destination: 'Kyoto, Japan',
      start_date: '2099-04-10', end_date: '2099-04-18', travellers_count: 2, currency: 'USD',
      budget: 4500, interests: [], pace: 'balanced', hard_constraints: [],
      soft_preferences: [], confirmed_by_user: false,
    },
    selected_flights: [], flight_options: [], hotel_options: [], selected_activities: [],
    activity_options: [], budget: summary, agent_envelopes: {}, validation_warnings: [],
    created_at: '2099-01-01T00:00:00Z', updated_at: '2099-01-01T00:00:00Z',
  }
}

function change(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(new RegExp(label, 'i')), { target: { value } })
}

function submit() {
  fireEvent.click(screen.getByRole('button', { name: /create trip brief/i }))
}

async function openBudget(summary?: BudgetSummary) {
  vi.mocked(createTrip).mockResolvedValue(plan(summary))
  submit()
  fireEvent.click(await screen.findByRole('button', { name: 'Budget Engine' }))
}

beforeEach(() => {
  vi.mocked(createTrip).mockReset()
  vi.mocked(listTrips).mockResolvedValue([])
  localStorage.setItem('wayfarer-theme', 'light')
  render(<App />)
  change('departure date', '2099-04-10')
  change('return date', '2099-04-18')
})

afterEach(() => {
  cleanup()
  localStorage.clear()
})

it('blocks submission without a destination', () => {
  change('^destination$', '')
  submit()
  expect(createTrip).not.toHaveBeenCalled()
})

it('blocks submission when the return date precedes departure', () => {
  change('return date', '2099-04-09')
  submit()
  expect(createTrip).not.toHaveBeenCalled()
})

it('blocks submission below the minimum budget', () => {
  change('target total budget', '50')
  submit()
  expect(createTrip).not.toHaveBeenCalled()
})

it('submits a valid brief and opens the workspace for confirmation', async () => {
  vi.mocked(createTrip).mockResolvedValue(plan())
  submit()
  expect(createTrip).toHaveBeenCalledWith(expect.objectContaining({ destination: 'Kyoto, Japan', budget: 4500 }))
  expect(await screen.findByRole('button', { name: /confirm brief & launch agents/i })).toBeTruthy()
})

it('shows an empty budget state before calculation', async () => {
  await openBudget()
  expect(screen.getByText(/budget details will appear here/i)).toBeTruthy()
})

it('renders itemized amounts, estimate labels, and a surplus', async () => {
  await openBudget(budget)
  const table = within(screen.getByRole('table'))
  expect(table.getByText('Estimated')).toBeTruthy()
  expect(table.getByText('Confirmed')).toBeTruthy()
  expect(table.getByText('$3,300.00')).toBeTruthy()
  expect(table.getByText('+$1,200.00')).toBeTruthy()
  expect(screen.getByText('Compare flexible fares.')).toBeTruthy()
})

it('shows the deficit with a negative balance', async () => {
  await openBudget({ ...budget, total_estimated_cost: 4600, remaining_balance: -100, is_within_budget: false })
  expect(within(screen.getByRole('table')).getByText('$-100.00')).toBeTruthy()
})

it('requests a cache bypass when refreshing live prices', async () => {
  const saved = plan(budget)
  saved.brief.confirmed_by_user = true
  vi.mocked(createTrip).mockResolvedValue(saved)
  vi.mocked(confirmTripBrief).mockResolvedValue(saved)
  vi.mocked(runOrchestration).mockResolvedValue(saved)
  submit()
  fireEvent.click(await screen.findByRole('button', { name: 'Refresh live prices' }))
  await waitFor(() => expect(runOrchestration).toHaveBeenCalledWith(saved.trip_id, true))
})

it('loads an editable Rome sample without calling the API', () => {
  fireEvent.click(screen.getByRole('button', { name: /5 days in Rome from Paris/i }))
  expect((screen.getByLabelText(/^destination$/i) as HTMLInputElement).value).toBe('Rome, Italy')
  expect((screen.getByLabelText(/departure origin/i) as HTMLInputElement).value).toBe('Paris, France')
  expect(screen.getByLabelText(/budget currency/i).textContent).toContain('EUR')
  const start = (screen.getByLabelText(/departure date/i) as HTMLInputElement).valueAsNumber
  const end = (screen.getByLabelText(/return date/i) as HTMLInputElement).valueAsNumber
  expect((end - start) / 86_400_000).toBe(4)
  expect(createTrip).not.toHaveBeenCalled()
})

it.each(['demo', 'live'] as const)('labels placeholder prices only for %s data', async (freshness) => {
  const saved = plan(budget)
  saved.agent_envelopes.flights = {
    agent_name: 'Flight researcher', status: 'success', warnings: [], duration_ms: 1,
    sources: [{ provider: 'Fixture', retrieved_at: '2099-01-01T00:00:00Z', freshness }],
  }
  vi.mocked(createTrip).mockResolvedValue(saved)
  submit()
  await screen.findByRole('button', { name: /confirm brief & launch agents/i })
  const banner = screen.queryByText(/demo data .* prices are placeholders/i)
  expect(Boolean(banner)).toBe(freshness === 'demo')
})

it('picks a travel pace from the dropdown with the keyboard', () => {
  fireEvent.click(screen.getByRole('button', { name: /5 days in Rome from Paris/i }))
  const pace = screen.getByLabelText(/travel pace/i)
  fireEvent.keyDown(pace, { key: 'ArrowDown' })
  expect(screen.getByRole('listbox')).toBeTruthy()
  fireEvent.keyDown(pace, { key: 'End' })
  fireEvent.keyDown(pace, { key: 'Enter' })
  expect(screen.queryByRole('listbox')).toBeNull()
  expect(pace.textContent).toContain('Fast-paced')
})
