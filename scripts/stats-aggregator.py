#!/usr/bin/env python3
"""
Stats Aggregator — aggregate rebooking statistics and compensation totals.
Input:  data/auto-rebooked.json, data/complex-resolved.json,
        data/escalated-cases.json, data/compensation-offers.json
Output: data/rebooking-stats.json
"""

import json
import os
import sys
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_json_safe(path):
    full_path = os.path.join(BASE_DIR, path)
    if not os.path.exists(full_path):
        return None
    with open(full_path) as f:
        return json.load(f)

def save_json(path, data):
    full_path = os.path.join(BASE_DIR, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w") as f:
        json.dump(data, f, indent=2)

def extract_list(data, *keys):
    """Extract a list from a dict using one of several possible keys."""
    if isinstance(data, list):
        return data
    if data is None:
        return []
    for key in keys:
        if key in data:
            val = data[key]
            return val if isinstance(val, list) else []
    return []

def main():
    auto_rebooked_data = load_json_safe("data/auto-rebooked.json")
    complex_resolved_data = load_json_safe("data/complex-resolved.json")
    escalated_data = load_json_safe("data/escalated-cases.json")
    compensation_data = load_json_safe("data/compensation-offers.json")

    auto_rebooked = extract_list(auto_rebooked_data, "rebookings", "passengers", "auto_rebooked")
    complex_resolved = extract_list(complex_resolved_data, "cases", "passengers", "resolved")
    escalated = extract_list(escalated_data, "cases", "passengers", "escalated")
    compensation_offers = extract_list(compensation_data, "offers", "passengers", "compensation_offers")

    total_auto = len(auto_rebooked)
    total_complex = len(complex_resolved)
    total_escalated = len(escalated)
    total_rebooked = total_auto + total_complex
    total_affected = total_rebooked + total_escalated

    # Compensation totals
    total_vouchers_usd = 0.0
    total_miles = 0
    total_hotel_usd = 0.0
    total_meals_usd = 0.0
    total_refunds_usd = 0.0
    total_liability_usd = 0.0

    for offer in compensation_offers:
        entitlements = offer.get("entitlements", {})
        total_vouchers_usd += float(entitlements.get("voucher_usd", 0) or 0)
        total_miles += int(entitlements.get("miles_bonus", 0) or 0)
        total_hotel_usd += float(entitlements.get("hotel_usd", 0) or 0)
        total_meals_usd += float(entitlements.get("meal_vouchers_usd", 0) or 0)
        total_refunds_usd += float(entitlements.get("fare_difference_refund_usd", 0) or 0)
        total_liability_usd += float(offer.get("total_liability_usd", 0) or 0)

    # Cabin match rate
    cabin_match_count = sum(
        1 for p in auto_rebooked + complex_resolved
        if p.get("original_cabin") == p.get("new_cabin")
    )
    cabin_match_rate = (cabin_match_count / total_rebooked * 100) if total_rebooked > 0 else 0

    # Same-day rebooking rate
    same_day_count = sum(
        1 for p in auto_rebooked + complex_resolved
        if p.get("same_day_rebook", True)  # default true if field not present
    )
    same_day_rate = (same_day_count / total_rebooked * 100) if total_rebooked > 0 else 0

    stats = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "passenger_counts": {
            "total_affected": total_affected,
            "auto_rebooked": total_auto,
            "complex_resolved": total_complex,
            "escalated_to_agents": total_escalated,
            "total_rebooked": total_rebooked,
            "rebooking_rate_pct": round(total_rebooked / total_affected * 100, 1) if total_affected > 0 else 0
        },
        "rebooking_quality": {
            "cabin_match_count": cabin_match_count,
            "cabin_match_rate_pct": round(cabin_match_rate, 1),
            "same_day_rebook_count": same_day_count,
            "same_day_rate_pct": round(same_day_rate, 1)
        },
        "compensation_liability": {
            "total_vouchers_usd": round(total_vouchers_usd, 2),
            "total_miles_issued": total_miles,
            "total_hotel_usd": round(total_hotel_usd, 2),
            "total_meal_vouchers_usd": round(total_meals_usd, 2),
            "total_fare_refunds_usd": round(total_refunds_usd, 2),
            "total_liability_usd": round(total_liability_usd, 2),
            "miles_estimated_value_usd": round(total_miles * 0.012, 2)
        }
    }

    save_json("data/rebooking-stats.json", stats)
    print("Stats aggregation complete.")
    print(f"  Total affected: {total_affected}")
    print(f"  Auto-rebooked: {total_auto}")
    print(f"  Complex resolved: {total_complex}")
    print(f"  Escalated: {total_escalated}")
    print(f"  Total compensation liability: ${total_liability_usd:,.2f}")

if __name__ == "__main__":
    main()
