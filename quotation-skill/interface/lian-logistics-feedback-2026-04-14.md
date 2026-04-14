---
date: 2026-04-14
source: Lian — feedback on logistics/DDP pricing calculation
---

# Lian's Feedback on Logistics & DDP Pricing

## Logistics Cost Structure (Two Parts)

### 1. Inbound Fee (Supplier → China Warehouse)
- Either **confirmed with supplier** directly, or
- **Approximated** (e.g., add 1 RMB/unit as estimate)
- Details are entered into the system manually

### 2. Outbound Fee (China Warehouse → Client)
- Input: carton dimensions + pieces per carton
- Compute: CBM or weight (carriers may charge by either)
- Charge basis depends on carrier — sometimes CBM, sometimes weight

## Data Sources for CBM / Carton Dimensions
- **Primary source:** Suppliers provide carton dimensions, CBM, and related data
- **Fallback (when suppliers are slow):** Estimate using similar products in the same category (e.g., glass bottles, clothing)

## Known Error Sources
- System's internal logistics formulas are **considered correct**
- Most pricing errors come from **wrong manual inputs**, not formula bugs
- Example: using uncompressed dimensions for soft items instead of compressed ones

## Frequently Missed Costs
1. **Surcharges for oversized cartons** — any side > 150 cm triggers a surcharge (often forgotten)
2. **Add-ons for fragile items** — wooden crates for fragile goods must be added manually (not yet modeled in the system)
