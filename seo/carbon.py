"""Page carbon estimate with the Sustainable Web Design Model v4 (sustainablewebdesign.org/estimating-digital-emissions).

Energy intensity per GB transferred (kWh/GB), operational + embodied:
  data centres 0.055 + 0.012, networks 0.059 + 0.013, user devices 0.080 + 0.081  ->  0.300 kWh/GB in total
Global average grid intensity: 494 gCO2e/kWh. No green-hosting or caching adjustment (every view treated as a first visit),
which matches the official Digital Carbon Ratings (e.g. 272.5 KB -> 0.040 g = A+ boundary).
An estimate from page weight only; real emissions depend on hosting, devices, networks and caching."""

OPERATIONAL = {"data_centres": 0.055, "networks": 0.059, "user_devices": 0.080}
EMBODIED = {"data_centres": 0.012, "networks": 0.013, "user_devices": 0.081}
KWH_PER_GB = sum(OPERATIONAL.values()) + sum(EMBODIED.values())
GRID_G_PER_KWH = 494
# Sustainable Web Design Digital Carbon Ratings (grams CO2e per page view, SWDM v4)
RATINGS = [("A+", 0.040), ("A", 0.079), ("B", 0.145), ("C", 0.209), ("D", 0.278), ("E", 0.359)]
METHOD = "Sustainable Web Design Model v4, global grid average 494 gCO2e/kWh, first-visit transfer (estimate)"


def rating(grams):
    g = round(grams, 3)  # the official thresholds are published to 3 decimals
    for name, limit in RATINGS:
        if g <= limit:
            return name
    return "F"


def estimate(transfer_bytes):
    if not transfer_bytes:
        return None
    gb = transfer_bytes / 1e9
    kwh = gb * KWH_PER_GB
    grams = kwh * GRID_G_PER_KWH
    return {"grams_per_view": round(grams, 3), "rating": rating(grams), "kwh_per_view": round(kwh, 7),
            "transfer_kb": round(transfer_bytes / 1000, 1), "method": METHOD}
