# Product Shortlisting & Quotation Assembly Pipeline

End-to-end pipeline from raw sourcing API results to quotation-ready JSON. Covers data transformation, filtering, selection, FOB calculation, specs generation, and JSON assembly in a single flow.

**Classification:** Sub-Skill of Quotation Bot (requires LLM judgment at Stages 2-3)

**Note:** The reference doc `raw-data-transformation.md` contains detailed field-by-field API mapping. This document describes the full pipeline that uses those mappings.

---

## Pipeline Overview

```
Raw sourcing results (~1,500 products)
    │
    ▼
┌──────────────────────────┐
│ Stage 0: Data Transform  │  ← Tool (deterministic)
│ + Quantity Defaults       │
│ + specs_text Generation   │
└──────────┬───────────────┘
           │ cleaned products with USD prices + specs
           ▼
┌──────────────────────────┐
│ Stage 1: Hard Filters    │  ← Tool (deterministic)
│ (eliminate disqualified)  │
└──────────┬───────────────┘
           │ ~100-300 survive
           ▼
┌──────────────────────────┐
│ Stage 2: Scoring &       │  ← Skill (LLM judgment)
│ Ranking                  │
└──────────┬───────────────┘
           │ ranked list
           ▼
┌──────────────────────────┐
│ Stage 3: Diversity       │  ← Skill (LLM judgment)
│ Selection (top N)        │
└──────────┬───────────────┘
           │ 3-10 selected
           ▼
┌──────────────────────────┐
│ Stage 4: Sanity Check    │  ← Tool (checklist validation)
└──────────┬───────────────┘
           │
           ▼
    Selected products
    (→ FOB Calculation → JSON Assembly → PDF)
```

---

## Stage 0: Data Transformation + Defaults (Deterministic)

Runs before any filtering. Transforms raw API products into clean records.

See `references/raw-data-transformation.md` for detailed field-by-field mapping. This section covers the logic gaps that aren't in that doc.

### 0.1: Quantity Defaults

When `customer_quantity` is 0, null, or missing in the SR:
- **Default to 100 units** per SKU
- Add metadata flag: `"quantity_defaulted": true`
- This affects the estimated total card and MOQ filtering (Stage 1.3)

### 0.2: specs_text Generation

The PDF template expects a `specs_text` string per option. This must be generated from the `spec_analysis` array in the raw data.

**Algorithm:**
```
1. Filter spec_analysis entries where match_status === "match" AND confidence !== "low"
2. For each matching entry, extract the product_value field
3. Deduplicate values (some specs repeat across entries)
4. Join into a comma-separated string, max ~120 characters
5. If no matching specs exist, fall back to extracting key terms from the product title
```

**Example — SR 4020 (fabric):**
```
spec_analysis entries with match:
  - Product Type: "Wrinkle-Resistant Cotton Fabric"
  - Material: "100% Cotton"  
  - Weight: "265gsm"
  - Finish: "Anti-wrinkle brushed"

→ specs_text: "100% Cotton, 265gsm, Anti-wrinkle brushed finish, Suitable for shirts"
```

**Example — SR 4064 (backpack):**
```
spec_analysis entries with match:
  - Product Category: "Outdoor Backpack"
  - Durability: "Wear-resistant, waterproof"
  - Material: "Oxford fabric"

→ specs_text: "Oxford fabric, Wear-resistant, Waterproof, Outdoor backpack"
```

**Fallback (no spec_analysis matches):**
Extract product attributes from the title by removing generic words (factory, wholesale, hot sale, etc.) and keeping descriptive terms.

### 0.3: Unit Awareness

Product prices in the raw data may be per-unit, per-meter, per-kg, or per-set depending on the product category:

| Category | Typical Unit | How to Detect |
|----------|-------------|---------------|
| Apparel/fabric | per meter/yard | Title contains "fabric", "textile", "cloth" + unit keywords |
| Drinkware/hardware | per piece | Default assumption |
| Chemicals/raw materials | per kg/liter | Title contains "kg", "liter", "powder", "resin" |
| Sets (coasters, cutlery) | per set | Title contains "set of", "pack of" |

**Current handling:** Treat all prices as per-unit. When a unit mismatch is detected (e.g., fabric priced per meter but SR says "pcs"), add a metadata warning:
```json
"unit_warning": "Price may be per-meter, not per-piece. Verify with supplier."
```

This does NOT block quotation generation — it flags the ambiguity for GL review.

---

## Stage 1: Hard Filters (Deterministic)

Apply sequentially. A product is eliminated if it fails ANY filter.

### Filter 1.1: Relevance Score Gate

Eliminate products with `relevance_score < 2` (on the 0-5 scale from Sourcing Logic).

- 0-1: clearly irrelevant (wrong category, wrong product type)
- 2: marginally relevant (keep for evaluation)
- 3-5: relevant to highly relevant

**Rationale:** The Sourcing Logic's relevance scoring already incorporates product-SR alignment. A score below 2 means even the search system thinks it's a poor match. Keeping these would add noise.

### Filter 1.2: Price Data Required

Eliminate products with no price data at all (`price` is null, empty, or "0").

Products must have at least one of:
- `price` (single value)
- `price_range` (min-max range)

**Rationale:** Cannot calculate FOB or present a quotation option without pricing.

### Filter 1.3: MOQ Fit

Eliminate products where `moq > 5 × customer_quantity`.

Example: customer wants 500 units → eliminate products with MOQ > 2,500.

**Exception:** If fewer than 10 products survive all other filters, relax this to `moq > 10 × customer_quantity` to avoid empty results.

**Rationale:** MOQ far exceeding customer needs makes the option impractical. The 5x threshold allows some negotiation room.

### Filter 1.4: Price Outlier Removal

After all other filters:
1. Calculate median price of surviving products (in USD)
2. Eliminate products with `price_usd > 2 × median_price`

**Rationale:** Extreme outliers are usually wrong category, premium/luxury variants, or data errors. They would confuse the customer.

### Filter 1.5: Veto Spec Compliance

Using the `veto_specs` from the sourcing `input_data` and each product's `spec_analysis`:

For each veto spec:
- Find the matching entry in the product's `spec_analysis` array (match by `spec_name`)
- If `match_status === "mismatch"` → eliminate the product

**Important:** If a veto spec has no matching entry in `spec_analysis` (the spec wasn't evaluated), do NOT eliminate — treat as unknown rather than failed. These products get a penalty in Stage 2 scoring.

**Rationale:** Veto specs represent hard customer requirements (e.g., "must be stainless steel"). Products that definitively fail these are non-starters.

### Stage 1 Output

Surviving products (expected: ~100-300 from an initial set of ~1,500) with their original data intact, plus a `filters_passed` metadata flag.

If zero products survive: trigger fallback — relax filters progressively (remove price outlier filter first, then relax MOQ to 10x, then lower relevance gate to 1). Log which relaxations were applied.

---

## Stage 2: Scoring & Ranking (LLM Judgment)

For each surviving product, compute a composite score.

### Scoring Dimensions

| Dimension | Default Weight | Calculation | Source Fields |
|-----------|---------------|-------------|---------------|
| **Relevance fit** | 30% | `relevance_score / 5` (normalize to 0-1) | `relevance_score` |
| **Re-rank spec match** | 25% | Weighted average of spec matches. For each `re_rank_spec`: if `spec_analysis` shows match → score = `re_rank_score / 10`; if mismatch → 0; if missing → 0.3 (neutral). Weight each by `re_rank_score` importance. | `re_rank_specs`, `spec_analysis` |
| **Price competitiveness** | 20% | Rank-based: cheapest product gets 1.0, most expensive gets 0.0, linear interpolation for rest. Uses USD-converted price. | `price`, `currency` |
| **MOQ fit** | 15% | `1 - min(abs(moq - customer_qty) / customer_qty, 1)`. Perfect match = 1.0, moq at 2x customer qty = 0.5. | `moq`, SR `quantity` |
| **Supplier quality** | 10% | Composite of available signals: `is_super_factory` (+0.3), `is_powerful_seller` (+0.2), `sale_quantity_90days` > "10K+" (+0.2), `low_refund_rate` = true (+0.15), `item_repurchase_rate` > 10% (+0.15). Normalize to 0-1. | `shop_info`, `sale_info`, `item_repurchase_rate`, `low_refund_rate` |

### Weight Adjustment (LLM Decision Point)

The default weights above are starting points. The LLM should adjust weights based on SR context:

| SR Signal | Weight Shift |
|-----------|-------------|
| Customer explicitly mentions budget/price constraint | Price competitiveness → 35%, reduce relevance to 20% |
| Customer mentions quality/certification requirements | Supplier quality → 20%, reduce price to 15% |
| High maturity SR (customer knows exactly what they want) | Relevance fit → 40%, reduce diversity pressure |
| Low maturity SR (exploratory) | Spread weights more evenly, increase diversity |

**Document the weight adjustment reasoning** in the output metadata for auditability.

### Stage 2 Output

Products sorted by composite score (descending), with per-dimension scores and the composite score attached.

---

## Stage 3: Diversity Selection (LLM Judgment)

From the ranked list, select the top N products ensuring quotation diversity.

### Option Count per SKU

| SKU Count in SR | Options per SKU | Rationale |
|----------------|----------------|-----------|
| 1 | Up to 10 | Single product — give breadth |
| 2-3 | Up to 5 each | Balanced variety |
| 4-5 | 3-5 each | Keep concise |
| 6+ | 3 each | Prioritize clarity |

### Diversity Rules

Apply in order of priority:

1. **No duplicate suppliers** — A supplier can appear at most once per SKU in the final selection. If the #2 ranked product is from the same supplier as #1, skip to #3.

2. **Price tier spread** — Divide the price range of top-20 products into 3 tiers (budget / mid / premium). Select at least 1 from each tier that has products. Prevents clustering all options at the same price point.

3. **Price leader inclusion** — The cheapest viable product (survived all filters, composite score > 0.4) must be included. Customers always want to see the most affordable option.

4. **Quality leader inclusion** — The product with the highest re-rank spec match score must be included. This is the "best fit" option regardless of price.

5. **Segment representation** — If the sourcing results include segment data (from Sourcing Logic's segmentation), include at least 1 product from each of the top 3 segments (if available), even if it slightly lowers the average composite score.

### Selection Algorithm

```
1. Start with empty selection
2. Add price leader (cheapest viable)
3. Add quality leader (highest spec match)
4. For each remaining slot:
   a. Take next-highest composite score from ranked list
   b. Check: same supplier already selected? → skip
   c. Check: would this create a price tier gap? → prefer a product from the underrepresented tier
   d. Check: segment represented? → if segments exist and a top-3 segment is missing, prefer that segment
   e. Add to selection
5. Validate final count matches option-count guidelines
```

### Stage 3 Output

Selected products with:
- `selection_reason` per product (e.g., "Price leader — lowest FOB at $1.82", "Best spec match — all re-rank specs aligned", "Diversity pick — represents sublimation blank segment")
- `selection_metadata`: { weights_used, adjustments_made, tiers_represented, segments_represented }

---

## Stage 4: Sanity Check (Validation)

Before passing to FOB calculation, validate:

- [ ] No price gaps > 5x between cheapest and most expensive option without explanation
- [ ] No duplicate supplier appearing for the same SKU
- [ ] All selected products have: price, at least one spec field, MOQ
- [ ] Customer's key requirements (from SR) are addressed by at least one option
- [ ] Remarks field (to be generated) captures meaningful differentiators
- [ ] If fewer than 3 products selected for a SKU, log a warning (not a blocker)

If issues found: adjust selection (swap problematic product for next-best from ranked list) and re-validate.

---

## Edge Cases

### Fewer than 10 products after Stage 1
- Skip diversity rules in Stage 3
- Include all surviving products (if fewer than the target option count)
- Add a metadata note: `"limited_pool": true`

### All products from same supplier
- This can happen for niche categories
- Include up to 3 products from that supplier (different products/variants)
- Add note in quotation remarks: "Limited supplier diversity for this product category"

### Tied composite scores
- Break ties by: (1) higher relevance_score, (2) lower price, (3) lower MOQ

### Multiple SKUs in one SR
- Run the entire Stage 1-4 pipeline independently per SKU
- Each SKU gets its own shortlist
- Cross-SKU supplier diversity is nice-to-have, not required

---

## Metrics to Track

| Metric | What It Measures | Target |
|--------|-----------------|--------|
| **Filter survival rate** | % of raw products surviving Stage 1 | 5-25% (too high = filters too loose, too low = too aggressive) |
| **Score distribution** | Spread of composite scores in Stage 2 | Should have meaningful variance (std dev > 0.15) |
| **Diversity coverage** | % of price tiers represented in selection | 100% (all 3 tiers if products exist) |
| **Customer acceptance** | Whether customer proceeds with at least 1 option from quotation | Track post-launch |
