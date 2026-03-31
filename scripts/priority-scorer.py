#!/usr/bin/env python3
"""
Priority Scorer — deterministic passenger rebooking priority algorithm.
Input:  data/enriched-passengers.json, data/loyalty-tiers.json
Output: data/priority-ranked.json

Scoring formula:
  score = loyalty_weight + fare_class_weight + special_needs_bonus + connection_bonus

Higher score = rebook first.
"""

import json
import os
import sys
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_json(path):
    with open(os.path.join(BASE_DIR, path)) as f:
        return json.load(f)

def save_json(path, data):
    full_path = os.path.join(BASE_DIR, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w") as f:
        json.dump(data, f, indent=2)

def score_passenger(passenger, tiers_config):
    tier_map = {t["tier"]: t for t in tiers_config["tiers"]}
    fare_weights = tiers_config["fare_class_weights"]
    needs_weights = tiers_config["special_needs_weights"]

    breakdown = {}

    # Loyalty tier weight
    tier = passenger.get("loyalty_tier", "none")
    loyalty_w = tier_map.get(tier, tier_map["none"])["priority_weight"]
    breakdown["loyalty"] = loyalty_w

    # Fare class weight
    fare_class = passenger.get("fare_class", "Q")
    fare_w = fare_weights.get(fare_class, 5)
    breakdown["fare_class"] = fare_w

    # Special needs bonus
    special_needs = passenger.get("special_needs", [])
    needs_bonus = 0
    for need in special_needs:
        # Normalize key: remove _age_XX suffixes, map to weight keys
        base_need = need.split("_age_")[0] if "_age_" in need else need
        # Look for partial key match
        for key, weight in needs_weights.items():
            if base_need.startswith(key.replace("_full", "").replace("_gate", "")):
                needs_bonus = max(needs_bonus, weight)
                break
    breakdown["special_needs"] = needs_bonus

    # Connection bonus — connecting passengers face larger disruption impact
    connections = passenger.get("connections", [])
    conn_bonus = 30 if len(connections) > 0 else 0
    breakdown["connections"] = conn_bonus

    # Connection risk bonus from enriched profile
    connection_risk = passenger.get("connection_risk", "none")
    risk_bonus = {"high": 20, "medium": 10, "low": 5, "none": 0}.get(connection_risk, 0)
    breakdown["connection_risk"] = risk_bonus

    total = loyalty_w + fare_w + needs_bonus + conn_bonus + risk_bonus
    return total, breakdown


def main():
    try:
        enriched = load_json("data/enriched-passengers.json")
    except FileNotFoundError:
        print("ERROR: data/enriched-passengers.json not found. Run assess-passengers phase first.", file=sys.stderr)
        sys.exit(1)

    tiers_config = load_json("data/loyalty-tiers.json")

    passengers = enriched.get("passengers", enriched) if isinstance(enriched, dict) else enriched
    if isinstance(enriched, dict) and "passengers" in enriched:
        passengers = enriched["passengers"]
    elif isinstance(enriched, list):
        passengers = enriched
    else:
        # Handle various output formats from the agent
        passengers = enriched.get("enriched_passengers", [])

    scored = []
    for p in passengers:
        total, breakdown = score_passenger(p, tiers_config)
        scored.append({
            **p,
            "priority_score": total,
            "score_breakdown": breakdown
        })

    # Sort descending by priority score
    scored.sort(key=lambda x: x["priority_score"], reverse=True)

    output = {
        "ranked_at": datetime.now(timezone.utc).isoformat(),
        "total_passengers": len(scored),
        "algorithm": "loyalty_weight + fare_class_weight + special_needs_bonus + connection_bonus",
        "passengers": scored
    }

    save_json("data/priority-ranked.json", output)
    print(f"Priority scoring complete. {len(scored)} passengers ranked.")
    for i, p in enumerate(scored[:10], 1):
        print(f"  {i}. {p.get('name', p.get('pnr', 'unknown'))} — score: {p['priority_score']} (tier: {p.get('loyalty_tier', 'none')}, fare: {p.get('fare_class', '?')})")


if __name__ == "__main__":
    main()
