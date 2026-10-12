# DESIGN.md — Wayfarer Visual System

## Creative direction: "The Traveller's Field Journal"
A refined travel workspace inspired by a well-kept field journal: warm paper, deep ink, cartographic lines, restrained terrain-inspired accents, and destination photography used with purpose. It should feel editorial and exploratory without looking like a generic purple-gradient AI dashboard.

## Design goals
- Make trip setup feel welcoming and straightforward.
- Make comparisons dense enough to be useful but easy to scan.
- Keep agent activity understandable without exposing implementation noise.
- Make budget and itinerary information feel trustworthy.
- Keep the dark and light themes equally designed, not one theme as an afterthought.

## Theme tokens
Use CSS variables; do not hard-code colors in components.

### Light
- `--bg`: `#F4F1E9` (warm limestone)
- `--surface`: `#FFFEFA` (paper)
- `--surface-muted`: `#EAE5D9`
- `--text`: `#202820`
- `--text-muted`: `#667067`
- `--border`: `#D8D3C7`
- `--primary`: `#245B4A` (forest)
- `--primary-hover`: `#194A3B`
- `--accent`: `#D28B45` (ochre)
- `--success`: `#397451`
- `--warning`: `#9A671F`
- `--danger`: `#A33F35`
- `--shadow`: `0 12px 30px rgba(36, 43, 34, .08)`

### Dark
- `--bg`: `#151B18`
- `--surface`: `#202923`
- `--surface-muted`: `#29352E`
- `--text`: `#F1F0E8`
- `--text-muted`: `#AAB5AA`
- `--border`: `#3A473E`
- `--primary`: `#8DB9A1`
- `--primary-hover`: `#A2CBB2`
- `--accent`: `#E1A766`
- `--success`: `#8DB99A`
- `--warning`: `#E1B66F`
- `--danger`: `#E28D80`
- `--shadow`: `0 14px 34px rgba(0, 0, 0, .24)`

## Typography
- Display: `DM Serif Display`, Georgia, serif.
- UI/body: `DM Sans`, system-ui, sans-serif.
- Data/metadata: `IBM Plex Mono`, ui-monospace, monospace.
Use a restrained hierarchy: editorial headings, highly legible body copy, compact mono labels for timestamps, prices, and status.

## Shape and spacing
- Main content max width: 1440px.
- Desktop page gutters: 32px; tablet: 24px; mobile: 16px.
- Spacing scale: 4, 8, 12, 16, 24, 32, 48, 64px.
- Cards: 14px radius; controls: 10px; chips: 999px only for compact tags.
- Use subtle borders and neutral shadows. No colored glow effects.

## Layout
- Persistent app shell with left navigation on desktop and compact navigation on mobile.
- Dashboard: greeting/context header, trip creation panel, recent trips, and agent workflow overview.
- Trip workspace: summary strip, tabbed Flights / Stays / Explore / Itinerary / Budget, and agent activity rail.
- Use a two-column layout for wide screens; collapse to one column on narrow screens.
- Flight/hotel comparisons should use aligned data rows/cards, not decorative tiles.

## Components
- Primary button: forest fill, high contrast, clear verb; minimum 44px height.
- Secondary button: transparent surface with border.
- Inputs: visible label, helper/error text, clear focus state.
- Status: text plus icon/shape; never color alone.
- Price: currency and period/total basis must be explicit.
- Source row: provider name, retrieval timestamp, freshness badge, outbound source link.
- Agent status: named task, concise action, state (queued/running/done/partial/failed), and optional duration.
- Itinerary item: time, activity, location, duration, cost/unknown, source, transfer note.
- Budget chart: always accompanied by a readable itemized table.
- Theme toggle: accessible name, keyboard operable, persisted preference, respects system theme on first visit.

## Motion
- Use short transitions (120–220ms), no bouncing.
- Respect `prefers-reduced-motion`.
- Do not animate essential information in a way that delays access.

## Accessibility
Target WCAG 2.1 AA. Semantic landmarks, logical headings, keyboard navigation, visible focus, accessible names, contrast checks in both themes, and non-color status cues are mandatory.

## Do
- Make source and freshness visible near the data they qualify.
- Use realistic whitespace and clear hierarchy.
- Use actual destination imagery only where it helps orientation or inspiration.
- Keep empty, loading, partial, and error states designed.

## Don't
- Don't invent live data or testimonials.
- Don't hide fees or whether a price is per night/per person/total.
- Don't imply the app books anything.
- Don't overuse gradients, glassmorphism, giant rounded pills, or decorative map motifs.
