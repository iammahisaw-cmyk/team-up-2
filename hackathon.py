import time
import random

# Pharmacy data
pharmacies = {
    "p1": {"name": "1mg Partner - Central", "distance_km": 2.2, "base_prep": 12, "stock_score": 0.92, "rating": 4.6, "courier_pool": 12},
    "p2": {"name": "1mg Partner - East",    "distance_km": 6.8, "base_prep": 18, "stock_score": 0.85, "rating": 4.2, "courier_pool": 8},
    "p3": {"name": "1mg Partner - West",    "distance_km": 4.0, "base_prep": 15, "stock_score": 0.75, "rating": 3.9, "courier_pool": 4},
    "p4": {"name": "1mg Cold Chain Hub",    "distance_km": 7.5, "base_prep": 20, "stock_score": 0.98, "rating": 4.8, "courier_pool": 10},
}

# ===== Functions =====

def travel_time(distance_km, traffic_factor):
    base = distance_km * 3.33   # 18 km/h = 3.33 min per km
    return int(round(base * traffic_factor))

def prep_time(items, base_prep, stock_score):
    prep = base_prep + max(0, items - 3) * 2
    stock_penalty = int(round((1 - stock_score) * 12))
    return prep + stock_penalty

def courier_wait(couriers):
    if couriers >= 10:
        return 3
    elif couriers >= 6:
        return 7
    elif couriers >= 3:
        return 12
    else:
        return 18

def predict_eta(items, cold_chain, promised_sla, weather, traffic, pharmacy):
    ph = pharmacies[pharmacy]
    prep = prep_time(items, ph["base_prep"], ph["stock_score"])
    wait = courier_wait(ph["courier_pool"])
    travel = travel_time(ph["distance_km"], traffic)
    cold = 8 if cold_chain else 0
    weather_delay = int(round((weather - 1.0) * (travel + 5))) if weather > 1.0 else 0
    
    total = prep + wait + travel + cold + weather_delay
    return total

def delay_risk(eta, promised_sla, items, cold_chain, traffic, weather, pharmacy):
    ph = pharmacies[pharmacy]
    reasons = []
    score = 0.0
    slack = promised_sla - eta
    
    if slack < 10:
        score += 0.4; reasons.append("Tight SLA (low buffer)")
    if ph["stock_score"] < 0.8:
        score += 0.2; reasons.append("Low stock probability")
    if ph["courier_pool"] < 5:
        score += 0.2; reasons.append("Low courier availability")
    if traffic > 1.2:
        score += 0.15; reasons.append("Heavy traffic")
    if weather > 1.15:
        score += 0.1; reasons.append("Bad weather")
    if cold_chain and pharmacy != "p4":
        score += 0.1; reasons.append("Cold-chain sensitive, not hub")

    if score < 0.35:
        label = "Low"
    elif score < 0.7:
        label = "Medium"
    else:
        label = "High"
    return label, reasons

def mitigation(eta, promised_sla, items, cold_chain, traffic, pharmacy):
    ph = pharmacies[pharmacy]
    recs = []
    slack = promised_sla - eta
    
    # Suggest alternate pharmacy
    best_eta = eta
    best_ph = pharmacy
    for pid, alt in pharmacies.items():
        alt_eta = predict_eta(items, cold_chain, promised_sla, 1.0, 1.0, pid)
        if alt_eta < best_eta - 5:
            best_eta = alt_eta
            best_ph = pid
    
    if best_ph != pharmacy:
        recs.append(f"Switch to {pharmacies[best_ph]['name']} (save {eta - best_eta} min)")
    if items >= 5 and slack < 10:
        recs.append("Split delivery: essentials first, rest later")
    if slack < 0:
        recs.append("Offer ₹100 coupon & upgrade delivery slot")
    if traffic > 1.2:
        recs.append("Suggest different delivery time (avoid peak traffic)")
    if cold_chain and pharmacy != "p4":
        recs.append("Route via Cold Chain Hub for safety")
    if not recs:
        recs.append("No changes needed — monitor order")
    return recs

# ===== Example Run =====
if __name__ == "__main__":
    # Example order
    items = 6
    cold_chain = True
    promised_sla = 75   # minutes
    weather = 1.3       # bad weather
    traffic = 1.4       # heavy traffic
    pharmacy = "p2"     # East partner
    
    eta = predict_eta(items, cold_chain, promised_sla, weather, traffic, pharmacy)
    risk, reasons = delay_risk(eta, promised_sla, items, cold_chain, traffic, weather, pharmacy)
    recs = mitigation(eta, promised_sla, items, cold_chain, traffic, pharmacy)
    
    print("Order placed at:", pharmacies[pharmacy]["name"])
    print("Predicted ETA:", eta, "minutes")
    print("Promised SLA:", promised_sla, "minutes")
    print("Delay Risk:", risk)
    print("Reasons:", reasons)
    print("Recommendations:")
    for r in recs:
        print(" -", r)
