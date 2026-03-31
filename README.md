# Passenger Rebooking Pipeline

Automated airline IRROPS recovery — disruption detection, priority scoring, inventory search, auto-rebooking, compensation calculation, and operational reporting using AO multi-agent orchestration.

## The Problem

150M+ passengers are disrupted by flight cancellations and delays annually. Manual rebooking is slow (often 4-8 hours), inconsistent (agents apply priority rules differently), and reactive. Diamond members sometimes wait longer than non-members. Unaccompanied minors get missed. Groups get split.

This pipeline automates the entire IRROPS recovery workflow — from disruption detection to passenger notification — in minutes, with consistent priority rules and complete audit trails.

## Workflow Diagram

```
flight-status.json (FLIFO feed)
        │
        ▼
┌─────────────────────┐
│  detect-disruption  │ claude-haiku-4-5
│  (IRROPS classifier)│──── verdict: fail ──→ [ no-disruption ] ──→ log false alarm
└─────────────────────┘
        │ advance
        ▼
┌─────────────────────┐
│  assess-passengers  │ claude-sonnet-4-6
│  (manifest enricher)│ → enriched-passengers.json
└─────────────────────┘
        │
        ▼
┌─────────────────────┐
│  run-priority-scorer│ python3 scripts/priority-scorer.py
│  (deterministic)    │ → priority-ranked.json
└─────────────────────┘
        │
        ▼
┌─────────────────────┐
│  search-inventory   │ claude-sonnet-4-6
│  (multi-option)     │──── rework ──→ assess-passengers (manifest gaps)
└─────────────────────┘
        │ advance
        ▼
┌─────────────────────┐
│  decide-rebooking   │ claude-haiku-4-5
│  (triage engine)    │──── rework ──→ search-inventory (expand search)
└─────────────────────┘
        │ advance
        ▼
┌──────────────────────┐
│ handle-complex-cases │ claude-sonnet-4-6
│ (groups, UMs, etc.)  │──── rework ──→ search-inventory
│                      │──── fail  ──→ [ escalate-to-agents ] ──→ agent review queue
└──────────────────────┘
        │ advance
        ▼
┌──────────────────────┐
│ calculate-compensation│ claude-haiku-4-5
│ (DOT + goodwill)     │ → compensation-offers.json
└──────────────────────┘
        │
        ▼
┌─────────────────────┐
│    count-stats      │ python3 scripts/stats-aggregator.py
│  (aggregation)      │ → rebooking-stats.json
└─────────────────────┘
        │
        ▼
┌─────────────────────┐
│  draft-notifications│ claude-haiku-4-5
│  (personalized)     │ → notifications/<PNR>-notification.md
└─────────────────────┘
        │
        ▼
┌─────────────────────┐
│  generate-report    │ claude-sonnet-4-6
│  (ops dashboard)    │ → reports/disruption-dashboard.md
└─────────────────────┘
```

## Quick Start

```bash
cd examples/passenger-rebooking

# Start the AO daemon
ao daemon start

# Trigger a rebooking pipeline run
ao queue enqueue \
  --title "passenger-rebooking" \
  --description "AO892 JFK-LAX cancelled mechanical — 189 passengers affected" \
  --workflow-ref rebook-passengers

# Watch it run
ao daemon stream --pretty

# Check results
cat reports/disruption-dashboard.md
ls notifications/
```

The pipeline also runs automatically every 15 minutes via the `disruption-monitor` schedule.

## Agents

| Agent | Model | Role |
|---|---|---|
| **disruption-detector** | claude-haiku-4-5 | Ingests flight status feed, classifies IRROPS events, estimates scope |
| **passenger-assessor** | claude-sonnet-4-6 | Enriches passenger manifest with loyalty data, special needs flags, connection risk |
| **inventory-searcher** | claude-sonnet-4-6 | Finds rebooking options per passenger — own metal, interline, alternate routings |
| **auto-rebooker** | claude-haiku-4-5 | Executes automatic rebookings for simple cases; flags complex ones |
| **complex-case-handler** | claude-sonnet-4-6 | Resolves groups, UMs, downgrades, multi-leg itineraries |
| **compensation-calculator** | claude-haiku-4-5 | Calculates DOT, EU 261, and goodwill entitlements per passenger |
| **notification-drafter** | claude-haiku-4-5 | Writes personalized passenger notifications (email + SMS) |
| **disruption-reporter** | claude-sonnet-4-6 | Produces real-time operational dashboard and executive summary |

## Priority Scoring

Passengers are ranked deterministically by `scripts/priority-scorer.py`:

```
score = loyalty_weight + fare_class_weight + special_needs_bonus + connection_bonus

Diamond:   100 pts   |  Business (J): 45 pts   |  Unaccompanied Minor:  40 pts
Platinum:   80 pts   |  Business (C): 40 pts   |  Same-day event:       35 pts
Gold:       60 pts   |  Prem Eco (W): 30 pts   |  Connecting flight:    30 pts
Silver:     40 pts   |  Economy (Y):  25 pts   |  Child under 5:        25 pts
No tier:    10 pts   |  Economy (Q):  10 pts   |  Wheelchair:           20 pts
```

Higher score = rebooked first. Diamond business class passenger with a connection scores 175+ points and goes to the top of the queue.

## Decision Routing

```
Auto-rebook criteria (ALL must be met):
  ✓ Single traveler or pair (not group 3+)
  ✓ Best option scores ≥ 70 points
  ✓ Same cabin or upgrade (no downgrade)
  ✓ No special needs flags
  ✓ Valid contact information

Complex case triggers:
  → Group of 3+ (must travel together)
  → Unaccompanied minor (UM — always agent-confirmed)
  → Wheelchair / mobility assistance
  → Only downgrade available
  → Connecting itinerary rebuild needed
  → No viable same-day options

Agent escalation (fail verdict):
  → Medical situations
  → Refund disputes
  → Cases with truly no options
```

## AO Features Demonstrated

| Feature | Where Used |
|---|---|
| **Scheduled workflows** | `disruption-monitor` every 15 min, `daily-disruption-summary` at 06:00 UTC |
| **Multi-agent pipeline** | 8 specialized agents, each with distinct model and role |
| **Decision contracts** | `detect-disruption`, `search-inventory`, `decide-rebooking`, `handle-complex-cases` |
| **Phase routing (non-linear)** | `fail` → no-disruption; `rework` loops between search ↔ rebook ↔ complex handler |
| **Command phases** | `python3` priority scorer and stats aggregator; `bash` for logging and queue output |
| **Retry policies** | `search-inventory` and `handle-complex-cases` retry up to 2x before escalation |
| **Output contracts** | Structured JSON outputs between every phase enable reliable data handoffs |
| **Mixed models** | claude-haiku-4-5 for speed (detector, auto-rebooker, calculator, notifier); claude-sonnet-4-6 for judgment (assessor, searcher, complex handler, reporter) |

## Requirements

No external API keys required for the core pipeline — all data flows through local files.

**MCP Servers (auto-installed via npx):**
- `@modelcontextprotocol/server-filesystem` — file read/write
- `@modelcontextprotocol/server-sequential-thinking` — structured reasoning for complex cases

**System Requirements:**
- Python 3.8+ (for priority scorer and stats aggregator)
- Node.js 18+ (for MCP servers via npx)
- AO daemon

**In production, connect to real data sources:**
- FLIFO feed → replace `data/flight-status.json` with live airline ops system feed
- Sabre/Amadeus GDS → replace `data/flight-inventory.json` with live inventory API
- Loyalty database → enrich passenger profiles with real-time tier status
- DCS (Departure Control System) → write confirmed rebookings back to check-in system

## Directory Structure

```
examples/passenger-rebooking/
├── .ao/workflows/
│   ├── agents.yaml            # 8 agent profiles
│   ├── phases.yaml            # 12 phases (agents + commands)
│   ├── workflows.yaml         # rebook-passengers workflow
│   ├── mcp-servers.yaml       # filesystem + sequential-thinking
│   └── schedules.yaml         # 15min monitor + daily summary
├── data/
│   ├── flight-status.json     # Seed: AO892/AO893 cancellation event
│   ├── passenger-manifest.json # Seed: 7 passengers, various needs
│   ├── loyalty-tiers.json     # Seed: tier weights and benefits
│   ├── flight-inventory.json  # Seed: 4 alternative flights
│   ├── compensation-rules.json # Seed: DOT, EU 261, goodwill tables
│   └── mct-reference.json     # Seed: MCTs for major US airports
├── scripts/
│   ├── priority-scorer.py     # Deterministic scoring algorithm
│   └── stats-aggregator.py    # Aggregation and liability totals
├── config/
│   └── rebooking-policy.json  # Configurable policy thresholds
├── notifications/             # Runtime: per-passenger notification files
├── reports/                   # Runtime: dashboard + executive summary
├── CLAUDE.md                  # Project context for agents
└── README.md
```

## Domain Glossary

| Term | Definition |
|---|---|
| **IRROPS** | Irregular Operations — any deviation from normal schedule |
| **PNR** | Passenger Name Record — unique booking reference |
| **MCT** | Minimum Connecting Time — minimum minutes to make a connection |
| **AOG** | Aircraft on Ground — unserviceable aircraft |
| **UM** | Unaccompanied Minor — child traveling alone, requires escort |
| **FLIFO** | Flight Information — real-time flight status data feed |
| **Codeshare** | Flight operated by one carrier, sold under another's number |
| **Interline** | Agreement allowing rebooking on partner carrier's flights |
| **EU 261/2004** | EU regulation: cash compensation for eligible delays/cancellations |
| **DOT** | US Department of Transportation aviation consumer rules |
| **Involuntary denied boarding** | Passenger bumped from confirmed flight — highest compensation trigger |
| **Cabin match** | Rebooking into same cabin class as original booking |
| **Downgrade** | Rebooking into lower cabin — triggers fare difference refund |
