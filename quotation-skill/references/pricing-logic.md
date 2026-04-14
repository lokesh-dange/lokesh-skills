# Pricing Logic

Rules for calculating customer-facing FOB prices from supplier quotes.

---

## Core Formula

```
FOB_customer_usd = supplier_price_usd × 1.10
```

Sourcy applies a **10% sourcing margin** on top of the supplier's price. This margin is confidential — the customer sees only the final FOB price.

### Rounding

Round `FOB_customer_usd` to **2 decimal places** (standard currency rounding, half-up).

Examples:
- Supplier quotes $1.98 → FOB = $1.98 × 1.10 = **$2.178** → **$2.18**
- Supplier quotes $0.04 → FOB = $0.04 × 1.10 = **$0.044** → **$0.04** (rounds down at this scale)
- Supplier quotes $2.20 → FOB = $2.20 × 1.10 = **$2.42**

### Minimum Margin

For very low-price items (FOB < $0.10), the 10% margin may round to $0.00. In these cases, apply a minimum margin of **$0.01/unit** to ensure Sourcy always has a non-zero margin.

---

## Currency Conversion

### When Conversion is Needed

Suppliers on 1688 typically quote in **CNY (Chinese Yuan)**. The supplier option input may provide:

1. `unit_price_usd` — pre-converted USD price (preferred, use directly)
2. `unit_price` + `price_currency` — price in original currency (needs conversion)
3. Both — use `unit_price_usd` if provided; fall back to conversion

### Conversion Method

```
supplier_price_usd = unit_price / exchange_rate
```

**Exchange rate source priority:**
1. Rate provided in the input payload (`exchange_rate` field if present)
2. Rate from the SR metadata or S-Cube
3. **Default fallback:** 1 USD = 7.20 CNY

When using the fallback rate, add a note in the metadata:
```json
"currency_note": "USD/CNY rate defaulted to 7.20. Actual rate at time of order may differ."
```

### Conversion Examples

| Supplier Price | Currency | Rate | USD Price | FOB (10%) |
|---------------|----------|------|-----------|-----------|
| ¥12.80 | CNY | 7.20 | $1.78 | $1.96 |
| ¥108.00 | CNY | 7.20 | $15.00 | $16.50 |
| $2.20 | USD | — | $2.20 | $2.42 |
| ¥0.30 | CNY | 7.20 | $0.04 | $0.04* |

*Minimum margin rule applies: actual FOB = $0.05 ($0.04 + $0.01 minimum).

---

## Confirmed vs Estimated Pricing

### Confirmed Pricing

The supplier has explicitly quoted a unit price for the specified quantity and specifications.

**Display format:** Single value.
```
$2.18/unit
```

**Conditions for confirmed:**
- `price_confirmed: true` in the supplier option
- Supplier responded to the bot with a specific price
- Price is tied to a stated MOQ

### Estimated Pricing

The supplier has not responded or has given only a rough range. Price is estimated from market data, catalog listings, or similar products.

**Display format:** Range with asterisk.
```
$1.65–$2.42*
```

**Calculation for estimated ranges:**
```
fob_min = price_range_usd.min × 1.10
fob_max = price_range_usd.max × 1.10
```

Round both min and max to 2 decimal places.

**Conditions for estimated:**
- `price_confirmed: false` in the supplier option
- `price_range_usd` is provided instead of a single price
- Supplier is non-responsive or only partially responded
- Price sourced from catalog listing without quantity-specific confirmation

### Approximate MOQ

When MOQ is estimated (supplier hasn't confirmed), prefix with tilde:
```
~500 pcs
```

### Asterisk Footnote

Every quotation with at least one estimated price must include this footnote at the bottom of Page 1:

> \* Estimated pricing. Final pricing confirmed upon supplier response.

The metadata JSON tracks this via `has_estimated_pricing: true`.

---

## Price Display Rules Summary

| Scenario | Price Display | MOQ Display | Footnote |
|----------|--------------|-------------|----------|
| Confirmed price, confirmed MOQ | `$2.18/unit` | `200 pcs` | None |
| Confirmed price, estimated MOQ | `$2.18/unit` | `~200 pcs` | None |
| Estimated price range | `$1.65–$2.42*` | `~500 pcs` | Asterisk footnote |
| No price available | Do not include option | — | — |

---

## Confidential Fields (Never Expose to Customer)

| Field | Contains | Risk if Exposed |
|-------|----------|-----------------|
| `supplier_price_usd` | Supplier's actual price before margin | Customer sees Sourcy margin |
| `target_price_usd` | Customer's stated budget | Suppliers could anchor to it |
| `unit_price` + `price_currency` | Raw supplier quote | Same as supplier_price_usd |
| `exchange_rate` | Conversion rate used | Enables back-calculation of margin |

The customer-facing PDF and text show ONLY `fob_price_usd` (or `fob_price_range_usd` for estimated). All other price fields exist only in the metadata JSON for internal use.

---

## Edge Cases

### Tiered Pricing

Some suppliers offer tiered pricing (lower unit price at higher quantities):
```
100-499 pcs: $2.50/unit
500-999 pcs: $2.20/unit
1000+ pcs:   $1.80/unit
```

**Rule:** Use the tier matching the customer's stated quantity from the SR. If quantity is 500 pcs, use the $2.20 tier. Show the applicable tier price only — do not show the full pricing ladder in the quotation.

Store the full pricing tiers in metadata for reference:
```json
"pricing_tiers": [
  {"min_qty": 100, "max_qty": 499, "unit_price_usd": 2.50},
  {"min_qty": 500, "max_qty": 999, "unit_price_usd": 2.20},
  {"min_qty": 1000, "max_qty": null, "unit_price_usd": 1.80}
]
```

### Logo / Customization Surcharges

Some suppliers quote a base price plus a customization surcharge:
```
Base: $2.00/unit
Logo printing: +$0.10/unit at MOQ 300
```

**Rule:** Include the surcharge in the FOB calculation when the SR requires that customization.

```
supplier_price = base + surcharge = $2.10
FOB = $2.10 × 1.10 = $2.31
```

Mention the surcharge context in Remarks (e.g., "Logo +$0.11 at MOQ 300") using the FOB version of the surcharge, not the raw supplier surcharge.

### Free Samples vs Paid Samples

Sample pricing is informational — not included in the FOB price. Mention in Remarks:
- "Sample: Free" or "Sample: $50 + shipping"

Do NOT apply 10% margin to sample fees.
