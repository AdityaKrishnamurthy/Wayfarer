import { TripPlan, ParsedPreferenceResult, TripBrief } from './types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000/api/v1'

// FastAPI returns either {code, message} (validation handler) or {detail: {code, message}} (HTTPException)
async function errorMessage(res: Response, fallback: string): Promise<string> {
  const body = await res.json().catch(() => ({}))
  return body?.message || body?.detail?.message || `${fallback} (${res.status})`
}

export async function parsePreference(prompt: string): Promise<ParsedPreferenceResult> {
  const res = await fetch(`${API_BASE}/trips/parse-preference`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt }),
  })
  if (!res.ok) {
    throw new Error(await errorMessage(res, "Failed to parse prompt"))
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
    throw new Error(await errorMessage(res, 'Failed to create trip'))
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

export async function runOrchestration(tripId: string, forceRefresh = false): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips/${tripId}/run${forceRefresh ? "?force_refresh=true" : ""}`, {
    method: 'POST',
  })
  if (!res.ok) {
    throw new Error(await errorMessage(res, "Failed to execute research agents"))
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

export async function updateTrip(tripId: string, payload: Partial<TripBrief>): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips/${tripId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    throw new Error(await errorMessage(res, 'Failed to update trip'))
  }
  return res.json()
}

export async function updateSelection(tripId: string, selection: { flight_id?: string; hotel_id?: string }): Promise<TripPlan> {
  const res = await fetch(`${API_BASE}/trips/${tripId}/selection`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(selection),
  })
  if (!res.ok) {
    throw new Error(await errorMessage(res, 'Failed to update selection'))
  }
  return res.json()
}

export async function deleteTrip(tripId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/trips/${tripId}`, { method: 'DELETE' })
  if (!res.ok && res.status !== 404) {
    throw new Error(await errorMessage(res, 'Failed to delete trip'))
  }
}
