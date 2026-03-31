# Passenger Rebooking Pipeline — Build Plan

## Overview

An airline passenger rebooking pipeline that handles irregular operations (IRROPS). When flights are cancelled or significantly delayed, the system detects the disruption, identifies affected passengers, scores them by rebooking priority (loyalty tier, connection risk, fare class, special needs), searches available inventory across alternative flights, automatically rebooks straightforward cases, escalates complex cases (groups, pets, unaccompanied minors, tight connections) for agent review, calculates compensation entitlements (EU 261, DOT rules, airline goodwill), generates passenger notifications, and produces operational dashboards and disruption reports.

Flight disruptions affect 150M+ passengers per year globally. Fast, fair, priority-based rebooking is the #1 driver of customer satisfaction during IRROPS. This example demonstrates AO handling real-time operations crisis management — multi-agent coordination under time pressure with complex decision routing.

## Agents

| Agent | Model | Role |
|---|---|---|
| **disruption-detector** | claude-haiku-4-5 | Monitors flight status data, identifies cancellations/long delays/diversions, determines disruption scope and affected flight legs |
| **passenger-assessor** | claude-sonnet-4-6 | Ingests passenger manifests for affected flights, enriches with loyalty/booking data, identifies special-needs passengers (UMs, wheelchair, pets, groups) |
| **priority-scorer** | claude-haiku-4-5 | Assigns rebooking priority score to each passenger based on loyalty tier, fare class, connection risk, special needs, time sensitivity |
| **inventory-searcher** | claude-sonnet-4-6 | Searches available flights for rebooking options — considers routing, cabin class, seat availability, connection legality (MCT), codeshare/interline partners |
| **auto-rebooker** | claude-haiku-4-5 | Executes automatic rebooking for clear-cut cases — single passenger, available seat in same cabin, no special handling needed |
| **complex-case-handler** | claude-sonnet-4-6 | Handles cases requiring judgment — groups that must stay together, downgrade/upgrade decisions, multi-leg rebookings, voluntary rebook offers on oversold alternatives |
| **compensation-calculator** | claude-haiku-4-5 | Determines compensation entitlements per regulation (EU 261/2004, DOT rules) and airline goodwill policy — cash, vouchers, miles, lounge access, hotel |
| **notification-drafter** | claude-haiku-4-5 | Generates personalized passenger notifications — rebooking confirmation, compensation offer, next-steps instructions |
| **disruption-reporter** | claude-sonnet-4-6 | Produces operational disruption dashboard — rebooking progress, unresolved cases, compensation liability, recovery metrics |

## Phase Pipeline

```
1. detect-disruption        (disruption-detector)     → ingest flight status, identify IRROPS event
   └─ on "fail" → no-disruption (false alarm, no action needed)
2. assess-passengers        (passenger-assessor)      → build affected passenger list with enriched profiles
3. score-priorities         (command: python3)         → deterministic priority scoring algorithm
4. search-inventory         (inventory-searcher)       → find rebooking options for all affected passengers
   └─ on "rework" → back to assess-passengers (manifest data incomplete, need re-enrichment)
5. decide-rebooking         (auto-rebooker)           → triage: auto-rebook simple cases, flag complex ones
   └─ on "rework" → back to search-inventory (no viable options found, expand search)
6. handle-complex-cases     (complex-case-handler)    → resolve flagged cases requiring human-level judgment
   └─ on "rework" → back to search-inventory (need to find more options for complex cases)
   └─ on "fail" → escalate-to-agents (cases that truly need human agents)
7. calculate-compensation   (compensation-calculator) → determine entitlements per regulation
8. count-stats              (command: python3)         → aggregate rebooking stats and compensation totals
9. draft-notifications      (notification-drafter)     → generate personalized passenger comms
10. generate-report         (disruption-reporter)      → produce disruption dashboard and recovery report
11. no-disruption           (command: bash)            → log false alarm, no action needed
12. escalate-to-agents      (command: bash)            → output unresolved cases to agent review queue
```

## Decision Contracts

### detect-disruption
- **advance** → confirmed disruption event with affected flights identified
- **fail** → no actual disruption detected (false alarm from data glitch)

Required fields: `verdict`, `reasoning`, `disruption_type` (cancellation/delay/diversion/equipment-swap), `affected_flights`, `affected_passenger_count`, `disruption_cause` (weather/mechanical/crew/atc/security), `estimated_recovery_time`

### search-inventory
- **advance** → rebooking options found for most/all passengers
- **rework** → manifest data has gaps, need passenger-assessor to re-enrich

Required fields: `verdict`, `reasoning`, `options_found_count`, `passengers_with_options`, `passengers_without_options`, `best_recovery_time`

### decide-rebooking
- **advance** → auto-rebooked simple cases, complex cases flagged for next phase
- **rework** → too few viable options, need broader inventory search (interline, next-day, alternate airports)

Required fields: `verdict`, `reasoning`, `auto_rebooked_count`, `complex_cases_count`, `no_option_count`

### handle-complex-cases
- **advance** → all complex cases resolved with a rebooking plan
- **rework** → need more inventory options for some cases
- **fail** → cases requiring human agent intervention (e.g., refund disputes, medical situations)

Required fields: `verdict`, `reasoning`, `resolved_count`, `escalated_count`, `escalation_reasons`

## MCP Servers

- **filesystem** — read/write all data files (manifests, inventory, rebooking records, notifications, reports)
- **sequential-thinking** — structured reasoning for priority scoring logic, compensation rule application, and complex case triage

## Data Files

| File | Purpose | Written By | Read By |
|---|---|---|---|
| `data/flight-status.json` | Flight status feed with cancellations, delays, diversions | Seed data | disruption-detector |
| `data/passenger-manifest.json` | Passenger list for affected flights with PNR, fare, loyalty data | Seed data | passenger-assessor |
| `data/loyalty-tiers.json` | Loyalty program tier definitions and rebooking priority weights | Seed data | passenger-assessor, priority-scorer |
| `data/flight-inventory.json` | Available flights for rebooking — seats, classes, connections | Seed data | inventory-searcher |
| `data/compensation-rules.json` | EU 261, DOT, and airline goodwill compensation tables | Seed data | compensation-calculator |
| `data/mct-reference.json` | Minimum connecting times by airport and terminal | Seed data | inventory-searcher |
| `data/disruption-assessment.json` | Disruption detection output — type, cause, scope | disruption-detector | passenger-assessor |
| `data/enriched-passengers.json` | Enriched passenger profiles with priority data | passenger-assessor | score-priorities |
| `data/priority-ranked.json` | Passengers ranked by rebooking priority score | score-priorities | inventory-searcher, auto-rebooker |
| `data/rebooking-options.json` | Available rebooking options per passenger | inventory-searcher | auto-rebooker, complex-case-handler |
| `data/auto-rebooked.json` | Completed automatic rebookings | auto-rebooker | compensation-calculator, notification-drafter |
| `data/complex-resolved.json` | Resolved complex rebooking cases | complex-case-handler | compensation-calculator, notification-drafter |
| `data/escalated-cases.json` | Cases requiring human agent review | complex-case-handler | escalate-to-agents |
| `data/compensation-offers.json` | Calculated compensation per passenger | compensation-calculator | notification-drafter, disruption-reporter |
| `data/rebooking-stats.json` | Aggregated rebooking statistics | count-stats | disruption-reporter |
| `notifications/` | Individual passenger notification files | notification-drafter | — |
| `reports/disruption-dashboard.md` | Operational disruption recovery dashboard | disruption-reporter | — |
| `reports/disruption-summary.md` | Executive summary of disruption and recovery | disruption-reporter | — |
| `data/false-alarm-log.json` | Log of false disruption alerts | no-disruption | — |
| `data/agent-review-queue.json` | Queue of cases for human agents | escalate-to-agents | — |

## Sample Data

### data/flight-status.json
```json
{
  "timestamp": "2026-03-31T14:30:00Z",
  "events": [
    {
      "flight_number": "AO892",
      "origin": "KJFK",
      "destination": "KLAX",
      "scheduled_departure": "2026-03-31T16:00:00Z",
      "status": "cancelled",
      "reason": "mechanical",
      "reason_detail": "Engine 2 oil pressure anomaly discovered during preflight — aircraft AOG pending inspection",
      "aircraft_reg": "N321AO",
      "aircraft_type": "A321neo",
      "passengers_booked": 189,
      "cancelled_at": "2026-03-31T14:15:00Z"
    },
    {
      "flight_number": "AO893",
      "origin": "KLAX",
      "destination": "KJFK",
      "scheduled_departure": "2026-03-31T23:30:00Z",
      "status": "cancelled",
      "reason": "mechanical",
      "reason_detail": "Return leg cancelled due to AO892 cancellation — no aircraft available",
      "aircraft_reg": "N321AO",
      "aircraft_type": "A321neo",
      "passengers_booked": 195,
      "cancelled_at": "2026-03-31T14:15:00Z"
    }
  ],
  "downstream_impacts": [
    {
      "flight_number": "AO445",
      "note": "12 passengers connecting from AO892 to AO445 (JFK→SFO, departs 21:00)"
    },
    {
      "flight_number": "AO118",
      "note": "8 passengers connecting from AO892 to AO118 (JFK→ORD via LAX, misconnect)"
    }
  ]
}
```

### data/passenger-manifest.json
```json
{
  "flight_number": "AO892",
  "passengers": [
    {
      "pnr": "ABC123",
      "name": "Sarah Chen",
      "loyalty_tier": "diamond",
      "loyalty_id": "AO-88991234",
      "fare_class": "J",
      "cabin": "business",
      "ticket_value_usd": 2450,
      "origin": "JFK",
      "final_destination": "LAX",
      "connections": [],
      "special_needs": [],
      "checked_bags": 2,
      "contact": {"email": "schen@example.com", "phone": "+1-555-0101"},
      "booking_channel": "direct",
      "ticket_type": "refundable"
    },
    {
      "pnr": "DEF456",
      "name": "Martinez Family",
      "loyalty_tier": "silver",
      "loyalty_id": "AO-44556677",
      "fare_class": "Y",
      "cabin": "economy",
      "ticket_value_usd": 890,
      "origin": "JFK",
      "final_destination": "LAX",
      "connections": [],
      "special_needs": ["group_of_4", "child_age_7", "child_age_3"],
      "checked_bags": 4,
      "contact": {"email": "rmartinez@example.com", "phone": "+1-555-0202"},
      "booking_channel": "ota",
      "ticket_type": "non-refundable"
    },
    {
      "pnr": "GHI789",
      "name": "James Wilson",
      "loyalty_tier": "none",
      "loyalty_id": null,
      "fare_class": "B",
      "cabin": "economy",
      "ticket_value_usd": 320,
      "origin": "JFK",
      "final_destination": "SFO",
      "connections": [{"flight": "AO445", "from": "LAX", "to": "SFO", "departs": "2026-03-31T21:00:00Z"}],
      "special_needs": [],
      "checked_bags": 1,
      "contact": {"email": "jwilson@example.com", "phone": "+1-555-0303"},
      "booking_channel": "direct",
      "ticket_type": "non-refundable"
    },
    {
      "pnr": "JKL012",
      "name": "Emma Thompson",
      "loyalty_tier": "gold",
      "loyalty_id": "AO-77889900",
      "fare_class": "W",
      "cabin": "premium_economy",
      "ticket_value_usd": 1100,
      "origin": "JFK",
      "final_destination": "LAX",
      "connections": [],
      "special_needs": ["wheelchair_gate"],
      "checked_bags": 1,
      "contact": {"email": "ethompson@example.com", "phone": "+1-555-0404"},
      "booking_channel": "direct",
      "ticket_type": "refundable"
    },
    {
      "pnr": "MNO345",
      "name": "Tyler Brooks",
      "loyalty_tier": "none",
      "loyalty_id": null,
      "fare_class": "M",
      "cabin": "economy",
      "ticket_value_usd": 280,
      "origin": "JFK",
      "final_destination": "ORD",
      "connections": [{"flight": "AO118", "from": "LAX", "to": "ORD", "departs": "2026-03-31T22:00:00Z"}],
      "special_needs": ["unaccompanied_minor_age_14"],
      "checked_bags": 1,
      "contact": {"email": "mbrooks@example.com", "phone": "+1-555-0505"},
      "booking_channel": "direct",
      "ticket_type": "non-refundable"
    }
  ]
}
```

### data/loyalty-tiers.json
```json
{
  "tiers": [
    {"tier": "diamond", "priority_weight": 100, "upgrade_eligible": true, "lounge_access": true, "rebooking_window_hours": 72},
    {"tier": "platinum", "priority_weight": 80, "upgrade_eligible": true, "lounge_access": true, "rebooking_window_hours": 48},
    {"tier": "gold", "priority_weight": 60, "upgrade_eligible": true, "lounge_access": false, "rebooking_window_hours": 48},
    {"tier": "silver", "priority_weight": 40, "upgrade_eligible": false, "lounge_access": false, "rebooking_window_hours": 24},
    {"tier": "none", "priority_weight": 10, "upgrade_eligible": false, "lounge_access": false, "rebooking_window_hours": 24}
  ],
  "fare_class_weights": {
    "F": 50, "J": 45, "C": 40, "D": 35, "W": 30, "Y": 25, "B": 20, "M": 15, "H": 12, "Q": 10, "V": 8, "S": 5
  },
  "special_needs_weights": {
    "unaccompanied_minor": 40,
    "wheelchair": 20,
    "service_animal": 15,
    "group_of_4": 10,
    "group_of_6": 15,
    "child_under_5": 25,
    "connecting_flight": 30,
    "same_day_event": 35
  }
}
```

### data/flight-inventory.json
```json
{
  "search_date": "2026-03-31",
  "route": "JFK-LAX",
  "available_flights": [
    {
      "flight_number": "AO896",
      "departure": "2026-03-31T18:30:00Z",
      "arrival": "2026-03-31T21:45:00Z",
      "aircraft": "B737-MAX9",
      "availability": {"first": 0, "business": 2, "premium_economy": 4, "economy": 18},
      "status": "on_time",
      "codeshare": null
    },
    {
      "flight_number": "AO898",
      "departure": "2026-03-31T21:00:00Z",
      "arrival": "2026-04-01T00:15:00Z",
      "aircraft": "A321neo",
      "availability": {"first": 0, "business": 0, "premium_economy": 2, "economy": 45},
      "status": "on_time",
      "codeshare": null
    },
    {
      "flight_number": "XX2201",
      "carrier": "PartnerAir",
      "departure": "2026-03-31T17:00:00Z",
      "arrival": "2026-03-31T20:15:00Z",
      "aircraft": "A330-300",
      "availability": {"first": 0, "business": 5, "premium_economy": 0, "economy": 12},
      "status": "on_time",
      "codeshare": "interline_partner"
    },
    {
      "flight_number": "AO900",
      "departure": "2026-04-01T07:00:00Z",
      "arrival": "2026-04-01T10:15:00Z",
      "aircraft": "B737-MAX9",
      "availability": {"first": 0, "business": 4, "premium_economy": 6, "economy": 85},
      "status": "scheduled",
      "codeshare": null
    }
  ],
  "alternate_routings": [
    {
      "routing": "JFK-SFO direct",
      "flight_number": "AO320",
      "departure": "2026-03-31T19:00:00Z",
      "arrival": "2026-03-31T22:30:00Z",
      "availability": {"economy": 22},
      "note": "For passengers with SFO final destination — avoids LAX connection"
    },
    {
      "routing": "JFK-ORD direct",
      "flight_number": "AO550",
      "departure": "2026-03-31T18:00:00Z",
      "arrival": "2026-03-31T20:00:00Z",
      "availability": {"economy": 35},
      "note": "For passengers with ORD final destination — avoids LAX connection"
    }
  ]
}
```

### data/compensation-rules.json
```json
{
  "eu261": {
    "applies_when": "flight departs from EU airport OR operated by EU carrier to EU destination",
    "applicable_here": false,
    "note": "JFK-LAX is domestic US — EU 261 does not apply",
    "rates": {
      "short_haul_under_1500km": 250,
      "medium_haul_1500_3500km": 400,
      "long_haul_over_3500km": 600
    },
    "currency": "EUR"
  },
  "dot_rules": {
    "applies_when": "US domestic or flights to/from US",
    "applicable_here": true,
    "involuntary_denied_boarding": {
      "arrival_1_2hr_late": "200% of one-way fare, max $775",
      "arrival_over_2hr_late": "400% of one-way fare, max $1,550"
    },
    "cancellation": {
      "note": "No mandatory cash compensation for cancellation under DOT rules, but airline must offer rebooking or refund",
      "refund_required_if": "passenger declines rebooking"
    }
  },
  "airline_goodwill": {
    "cancellation_voucher_usd": 200,
    "delay_over_3hr_voucher_usd": 100,
    "meal_voucher_usd": 25,
    "hotel_per_night_usd": 175,
    "ground_transport_usd": 50,
    "miles_bonus": {
      "diamond": 10000,
      "platinum": 7500,
      "gold": 5000,
      "silver": 2500,
      "none": 1000
    },
    "lounge_access_hours": 4,
    "upgrade_on_rebook": "loyalty_gold_and_above_if_available"
  }
}
```

### data/mct-reference.json
```json
{
  "description": "Minimum Connecting Times by airport",
  "airports": {
    "KLAX": {"domestic_domestic": 75, "domestic_international": 120, "international_domestic": 120},
    "KJFK": {"domestic_domestic": 60, "domestic_international": 90, "international_domestic": 90},
    "KSFO": {"domestic_domestic": 60, "domestic_international": 90, "international_domestic": 90},
    "KORD": {"domestic_domestic": 75, "domestic_international": 120, "international_domestic": 120}
  },
  "unit": "minutes"
}
```

## Scripts

### scripts/priority-scorer.py
- **Input**: `data/enriched-passengers.json`, `data/loyalty-tiers.json`
- **Output**: `data/priority-ranked.json`
- **Run**: `python3 scripts/priority-scorer.py`
- Deterministic scoring: `score = loyalty_weight + fare_weight + connection_bonus + special_needs_weight + time_sensitivity_bonus`
- Sorts passengers descending by score — highest priority rebooked first
- Outputs ranked list with score breakdown for transparency

### scripts/stats-aggregator.py
- **Input**: `data/auto-rebooked.json`, `data/complex-resolved.json`, `data/escalated-cases.json`, `data/compensation-offers.json`
- **Output**: `data/rebooking-stats.json`
- **Run**: `python3 scripts/stats-aggregator.py`
- Counts: total affected, auto-rebooked, complex-resolved, escalated, refund-requested
- Sums: total compensation liability (vouchers, miles value, hotel, meals)
- Calculates: average rebooking delay, % rebooked same-day, cabin match rate

## Schedules

```yaml
schedules:
  - id: disruption-monitor
    cron: "*/15 * * * *"       # Every 15 minutes — check flight status for disruptions
    workflow_ref: rebook-passengers
    enabled: true

  - id: daily-disruption-summary
    cron: "0 6 * * *"          # Daily at 06:00 UTC — summary of previous day's disruptions
    workflow_ref: rebook-passengers
    enabled: true
```

## README Outline

1. **What This Is** — Passenger rebooking pipeline for airline IRROPS using AO
2. **The Problem** — 150M+ passengers disrupted annually; manual rebooking is slow, inconsistent, and unfair
3. **How It Works** — Phase-by-phase walkthrough: detect → assess → score → search → rebook → compensate → notify
4. **Quick Start** — `ao daemon start`, triggering a rebooking run
5. **Architecture** — Agent diagram showing data flow between phases
6. **Priority Scoring** — How passengers are ranked (loyalty + fare + connections + special needs)
7. **Decision Routing** — Auto-rebook vs complex case handling vs agent escalation
8. **Compensation Rules** — EU 261, DOT, airline goodwill — how entitlements are calculated
9. **Configuration** — Customizing loyalty tiers, compensation amounts, MCT data
10. **Domain Glossary** — IRROPS, PNR, MCT, fare classes, etc.

## Directory Structure

```
examples/passenger-rebooking/
├── .ao/workflows/
│   ├── agents.yaml
│   ├── phases.yaml
│   ├── workflows.yaml
│   ├── mcp-servers.yaml
│   └── schedules.yaml
├── PLAN.md
├── CLAUDE.md
├── README.md
├── data/
│   ├── flight-status.json           # Seed: flight status feed
│   ├── passenger-manifest.json      # Seed: affected passenger list
│   ├── loyalty-tiers.json           # Seed: tier definitions + weights
│   ├── flight-inventory.json        # Seed: available rebooking flights
│   ├── compensation-rules.json      # Seed: EU 261, DOT, goodwill tables
│   ├── mct-reference.json           # Seed: minimum connecting times
│   ├── disruption-assessment.json   (runtime)
│   ├── enriched-passengers.json     (runtime)
│   ├── priority-ranked.json         (runtime)
│   ├── rebooking-options.json       (runtime)
│   ├── auto-rebooked.json           (runtime)
│   ├── complex-resolved.json        (runtime)
│   ├── escalated-cases.json         (runtime)
│   ├── compensation-offers.json     (runtime)
│   ├── rebooking-stats.json         (runtime)
│   ├── false-alarm-log.json         (runtime)
│   └── agent-review-queue.json      (runtime)
├── notifications/                   (runtime — per-passenger notification files)
├── reports/
│   ├── disruption-dashboard.md      (runtime)
│   └── disruption-summary.md        (runtime)
├── scripts/
│   ├── priority-scorer.py
│   └── stats-aggregator.py
└── config/
    └── rebooking-policy.json
```

## Domain Concepts

| Term | Definition |
|---|---|
| **IRROPS** | Irregular Operations — any deviation from normal schedule (cancellation, delay, diversion) |
| **PNR** | Passenger Name Record — unique booking reference (e.g., ABC123) |
| **MCT** | Minimum Connecting Time — minimum time needed to make a connection at a given airport |
| **Fare class** | Single-letter code indicating booking class and fare rules (F=first, J=business, Y=full economy, etc.) |
| **AOG** | Aircraft on Ground — plane is unserviceable and cannot fly |
| **Codeshare** | Flight operated by one airline but sold under another's flight number |
| **Interline** | Agreement between airlines to accept each other's tickets on their flights |
| **EU 261/2004** | European regulation mandating compensation for delays/cancellations on EU flights |
| **DOT** | US Department of Transportation — regulates US domestic aviation consumer rights |
| **Involuntary denied boarding** | When airline bumps a confirmed passenger — triggers highest compensation |
| **Voluntary rebook** | Passenger offered incentives to take a later flight (oversold situations) |
| **Cabin match** | Rebooking passenger into the same cabin class they originally purchased |
| **Downgrade** | Rebooking into a lower cabin class — triggers fare difference refund |
| **UM** | Unaccompanied Minor — child traveling alone, requires special handling and escort |
| **FLIFO** | Flight Information — real-time flight status data feed |
