export type Freshness = 'live' | 'cached' | 'estimated' | 'demo'

export type Currency = 'USD' | 'EUR' | 'GBP' | 'INR' | 'JPY' | 'AUD' | 'CAD' | 'SGD'

export type TravelPace = 'relaxed' | 'balanced' | 'fast'

export interface ProviderSource {
  provider: string
  external_id?: string
  url?: string
  retrieved_at: string
  freshness: Freshness
}

export interface TripBrief {
  id: string
  origin: string
  destination: string
  start_date: string
  end_date: string
  travellers_count: number
  currency: Currency
  budget: number
  interests: string[]
  pace: TravelPace
  accessibility_needs?: string
  hard_constraints: string[]
  soft_preferences: string[]
  confirmed_by_user: boolean
}

export interface FlightSegment {
  departure_airport: string
  arrival_airport: string
  departure_time: string
  arrival_time: string
  carrier: string
  flight_number: string
  duration_minutes: number
}

export interface FlightOption {
  id: string
  airline: string
  flight_number: string
  departure_airport: string
  arrival_airport: string
  departure_time: string
  arrival_time: string
  duration_minutes: number
  stops: number
  price: number
  currency: Currency
  cabin_class: string
  segments: FlightSegment[]
  source: ProviderSource
}

export interface HotelOption {
  id: string
  name: string
  location: string
  rating?: number
  price_per_night: number
  nights: number
  total_price: number
  currency: Currency
  amenities: string[]
  cancellation_policy?: string
  source: ProviderSource
}

export interface ActivityOption {
  id: string
  title: string
  description: string
  location: string
  category: string
  estimated_duration_minutes: number
  cost: number
  cost_known?: boolean
  currency: Currency
  booking_required: boolean
  source: ProviderSource
  tags: string[]
}

export interface ItinerarySlot {
  time_window: string
  title: string
  description: string
  activity?: ActivityOption
  estimated_cost: number
  transfer_notes?: string
}

export interface ItineraryDay {
  day_number: number
  date: string
  title: string
  slots: ItinerarySlot[]
  daily_cost: number
  notes?: string
}

export interface ItineraryPlan {
  days: ItineraryDay[]
  total_days: number
  pacing_notes?: string
}

export interface BudgetItem {
  category: string
  description: string
  amount: number
  currency: Currency
  is_estimated: boolean
}

export interface BudgetSummary {
  total_budget: number
  currency: Currency
  flight_cost: number
  hotel_cost: number
  activities_cost: number
  contingency_allowance: number
  total_estimated_cost: number
  remaining_balance: number
  is_within_budget: boolean
  items: BudgetItem[]
  trade_off_suggestions: string[]
}

export interface AgentResultEnvelope {
  agent_name: string
  status: 'idle' | 'running' | 'success' | 'partial' | 'failed' | 'skipped'
  sources: ProviderSource[]
  warnings: string[]
  duration_ms: number
}

export interface TripPlan {
  trip_id: string
  brief: TripBrief
  selected_flights: FlightOption[]
  flight_options: FlightOption[]
  selected_hotel?: HotelOption
  hotel_options: HotelOption[]
  selected_activities: ActivityOption[]
  activity_options: ActivityOption[]
  itinerary?: ItineraryPlan
  budget?: BudgetSummary
  agent_envelopes: Record<string, AgentResultEnvelope>
  validation_warnings: string[]
  created_at: string
  updated_at: string
}

export interface ParsedPreferenceResult {
  extracted_brief?: {
    origin: string
    destination: string
    start_date: string
    end_date: string
    travellers_count: number
    currency: Currency
    budget: number
    interests: string[]
    pace: TravelPace
    accessibility_needs?: string
    hard_constraints: string[]
    soft_preferences: string[]
  }
  confidence: number
  unresolved_fields: string[]
  clarifying_questions: string[]
  assumptions_made: string[]
  raw_prompt_summary: string
}
