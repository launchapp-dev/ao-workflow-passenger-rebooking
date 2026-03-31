# Passenger Rebooking Pipeline

## What This Repo Does

Automated airline IRROPS (Irregular Operations) recovery pipeline. When flights are cancelled or significantly delayed, this system:

1. Detects the disruption event from flight status data
2. Identifies all affected passengers (including downstream misconnects)
3. Scores and ranks passengers by rebooking priority (loyalty tier, fare class, special needs, connection risk)
4. Searches available inventory across own flights, interline partners, and alternate routings
5. Auto-rebooks straightforward cases; escalates complex ones (groups, UMs, wheelchair, downgrades)
6. Calculates compensation entitlements per DOT rules and airline goodwill policy
7. Drafts personalized passenger notifications
8. Generates operational dashboard and executive summary reports

## Key Concepts

| Term | Meaning |
|---|---|
| **IRROPS** | Irregular Operations — flight cancelled, delayed >2hr, or diverted |
| **PNR** | Passenger Name Record — booking reference (e.g., ABC123) |
| **MCT** | Minimum Connecting Time — minimum minutes to make a connection at each airport |
| **UM** | Unaccompanied Minor — child traveling alone, requires escort and special handling |
| **AOG** | Aircraft on Ground — plane is unserviceable |
| **Fare class** | Single letter indicating booking class (F/J/C=premium, W=premium economy, Y/B/M/Q=economy) |
| **EU 261** | EU regulation mandating cash compensation for delays on EU-departing or EU-carrier flights |
| **DOT rules** | US Department of Transportation consumer protection rules |

## Data Flow

```
flight-status.json
      ↓
disruption-assessment.json (detect-disruption)
      ↓
enriched-passengers.json (assess-passengers)
      ↓
priority-ranked.json (scripts/priority-scorer.py)
      ↓
rebooking-options.json (search-inventory)
      ↓
auto-rebooked.json + complex flags (decide-rebooking)
      ↓
complex-resolved.json + escalated-cases.json (handle-complex-cases)
      ↓
compensation-offers.json (calculate-compensation)
      ↓
rebooking-stats.json (scripts/stats-aggregator.py)
      ↓
notifications/<PNR>-notification.md (draft-notifications)
      ↓
reports/disruption-dashboard.md + reports/disruption-summary.md (generate-report)
```

## Seed Data

The `data/` directory contains seed data for testing:
- `flight-status.json` — AO892 JFK→LAX cancelled due to mechanical, cascading to AO893 return
- `passenger-manifest.json` — 7 passengers: Diamond/Platinum business, groups, UM, wheelchair, economy
- `loyalty-tiers.json` — Tier weights and benefits for priority scoring
- `flight-inventory.json` — Available flights: AO896, AO898, XX2201 (interline), AO900 (next-day)
- `compensation-rules.json` — DOT rules, EU 261 (N/A for this route), goodwill amounts
- `mct-reference.json` — Minimum connecting times for KLAX, KJFK, KSFO, KORD

## Agents

| Agent | Model | Responsibility |
|---|---|---|
| disruption-detector | claude-haiku-4-5 | FLIFO ingestion, IRROPS classification |
| passenger-assessor | claude-sonnet-4-6 | Manifest enrichment, special needs identification |
| inventory-searcher | claude-sonnet-4-6 | Multi-option search, MCT validation, interline options |
| auto-rebooker | claude-haiku-4-5 | Triage and execute simple rebookings |
| complex-case-handler | claude-sonnet-4-6 | Groups, UMs, downgrades, multi-leg rebuilds |
| compensation-calculator | claude-haiku-4-5 | DOT/EU 261/goodwill entitlement calculation |
| notification-drafter | claude-haiku-4-5 | Personalized passenger communications |
| disruption-reporter | claude-sonnet-4-6 | Operational dashboard and executive summary |

## Rebooking Policy

Key rules defined in `config/rebooking-policy.json`:
- Groups ≤ 2 people can be auto-rebooked; groups of 3+ require complex handler
- Auto-rebook only when best option scores ≥ 70 points
- No automatic downgrades — always presented as passenger choice
- UMs always require agent confirmation before rebooking is finalized
- Meal vouchers triggered after 3-hour wait; hotel triggered for overnight disruptions

## Running the Pipeline

```bash
# Start the daemon
ao daemon start

# Trigger a rebooking run manually
ao queue enqueue --title "passenger-rebooking" --description "AO892 cancelled mechanical" --workflow-ref rebook-passengers

# Watch the pipeline run
ao daemon stream --pretty

# Check results
cat reports/disruption-dashboard.md
ls notifications/
```
