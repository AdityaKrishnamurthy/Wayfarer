import { TripPlan, ParsedPreferenceResult, TripBrief } from './types'

const API_BASE = 'http://localhost:8000/api/v1'

export async function parsePreference(prompt: string): Promise<ParsedPreferenceResult> {
  const res = await fetch(`${API_BASE}/trips/parse-preference`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt }),
  })
  if (!res.ok) {
    throw new Error(`Failed to parse prompt: ${res.statusText}`)
  }
  return res.json()
}

export async function createTrip(payload: Partial<TripBrief>): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.message || `Failed to create trip (${res.status})`)
  }
  return res.json()
}

export async function getTrip(tripId: string): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips/${tripId}`)
  if (!res.ok) {
    throw new Error(`Failed to fetch trip: ${res.statusText}`)
  }
  return res.json()
}

export async function confirmTripBrief(tripId: string): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips/${tripId}/confirm`, {
    method: 'POST',
  })
  if (!res.ok) {
    throw new Error(`Failed to confirm brief: ${res.statusText}`)
  }
  return res.json()
}

export async function runOrchestration(tripId: string): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips/${tripId}/run`, {
    method: 'POST',
  })
  if (!res.ok) {
    throw new Error(`Failed to execute research agents: ${res.statusText}`)
  }
  return res.json()
}

export async function listTrips(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/trips`)
  if (!res.ok) {
    return []
  }
  return res.json()
}
