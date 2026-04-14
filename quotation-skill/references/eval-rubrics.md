# Eval Rubrics — Quotation Bot (Workflow 1)

How to evaluate the quality of quotation generation runs.

---

## Scoring Philosophy

Use rubrics for consistency, not false precision. Prefer binary checks (pass/fail) for deterministic steps. Reserve judgment scores (1-5) for LLM decision points where output quality varies meaningfully. Do not score what you cannot observe — label it `unknown` rather than guessing.

---

## Binary Gates (Pass/Fail)

These are hard requirements. If ANY gate fails, the run fails regardless of other scores.

### Gate 1: Veto Compliance

**Question:** Did any product that definitively fails a veto spec make it into the final quotation?

**Check:** For each selected product, verify that no entry in its `spec_analysis` has `match_status === "mismatch"` for any veto spec.

**Pass:** All selected products either match or have no evaluation for each veto spec.
**Fail:** Any selected product has a confirmed mismatch on a veto spec.

### Gate 2: FOB Calculation Accuracy

**Question:** Is `fob_price_usd = unit_price_usd × 1.10` correct for every option?

**Check:** Recalculate FOB for each option. Allow $0.01 rounding tolerance.

**Pass:** All FOB prices within tolerance.
**Fail:** Any FOB price is off by more than $0.01.

### Gate 3: Metadata Hygiene

**Question:** Do any customer-facing outputs (PDF, text, interactive) contain internal-only fields?

**Check fields that must NOT appear in customer output:**
- `supplier_id`
- `supplier_name` (actual company name — "Supplier A/B/C" labels are fine)
- `product_url`
- `supplier_price_usd`
- `platform`
- `unit_price` (raw supplier price)
- `price_currency` (raw CNY)
- `exchange_rate`
- `selection_reason` (internal)
- `title_origin` (Chinese title)

**Pass:** None of the above appear in PDF, text, or interactive output.
**Fail:** Any internal field appears in customer-facing output.

### Gate 4: Quotation ID Format

**Question:** Is the quotation ID in the correct format?

**Check:** Must match `#YYYYMMDD/SR_ID/CC/SEQUENCE` where CC is 2-letter country code and SEQUENCE is 4-digit zero-padded.

**Pass:** Format is correct.
**Fail:** Format is wrong.

---

## Judgment Scores (1-5)

Score only after all binary gates pass.

### Dimension 1: Shortlist Quality (Weight: 25%)

**Question:** Are the selected products genuinely the best options from the available pool?

| Score | Description | Evidence |
|-------|------------|----------|
| 5 | Optimal — human reviewer agrees with all selections | Top-scored products selected, no obviously better product left out |
| 4 | Strong — at most 1 product could be swapped for a better option | Minor suboptimal choice, but not impactful |
| 3 | Adequate — selections are reasonable but 2-3 better options exist | Missed a clearly competitive product |
| 2 | Weak — several obviously better products were skipped | Selection logic appears flawed |
| 1 | Poor — selections seem random or poorly justified | No alignment between scores and selections |

**How to evaluate:** Compare selected products against the full ranked list. Check if any product ranked higher (by composite score) was skipped without a diversity or de-duplication reason.

### Dimension 2: Option Diversity (Weight: 20%)

**Question:** Do the selected options provide meaningful variety for the customer?

| Score | Description | Evidence |
|-------|------------|----------|
| 5 | Excellent spread — multiple price tiers, different suppliers, different spec profiles | All 3 price tiers represented, no duplicate suppliers, specs vary |
| 4 | Good spread — most tiers covered, minor clustering | 2 of 3 tiers covered, or 2 options at very similar price |
| 3 | Moderate — some clustering but customer still has choices | Half the options are at similar price/specs |
| 2 | Limited — most options look similar | Same price tier, similar specs, limited differentiation |
| 1 | No diversity — options are essentially duplicates | Same supplier, same price, same specs |

### Dimension 3: Quotation Completeness (Weight: 20%)

**Question:** Does the quotation have all required information filled in correctly?

| Score | Description | Evidence |
|-------|------------|----------|
| 5 | Complete — all fields populated, no placeholders, disclaimers present | Every option has: price, MOQ, at least 2 specs, image, remarks |
| 4 | Mostly complete — 1-2 minor gaps | One option missing image or one spec field empty |
| 3 | Adequate — some gaps but usable | Multiple missing images or specs |
| 2 | Incomplete — significant gaps | Options missing price or MOQ (critical fields) |
| 1 | Unusable — too many gaps to send to customer | Multiple options with critical missing data |

### Dimension 4: Presentation Quality (Weight: 15%)

**Question:** Are the outputs well-formatted and professional?

| Score | Description | Evidence |
|-------|------------|----------|
| 5 | Professional — PDF renders perfectly, text table aligns, brand applied | No formatting issues, images display, tables aligned |
| 4 | Good — minor cosmetic issues | One image broken, slight alignment issue |
| 3 | Acceptable — functional but rough | Multiple formatting issues but all data readable |
| 2 | Poor — significant formatting problems | Tables broken, images missing, hard to read |
| 1 | Broken — output is not usable | PDF fails to generate, text garbled |

### Dimension 5: Selection Reasoning (Weight: 20%)

**Question:** Are the `selection_reason` fields meaningful and accurate?

| Score | Description | Evidence |
|-------|------------|----------|
| 5 | Insightful — each reason is specific and differentiating | "Price leader — lowest FOB at $1.54 with adequate 500ml capacity" |
| 4 | Good — reasons are accurate and helpful | "Strong spec match — meets all re-rank criteria" |
| 3 | Generic — reasons are correct but not specific | "Good option" or "Competitive price" |
| 2 | Vague — reasons don't explain why this option over alternatives | "Selected based on score" |
| 1 | Missing or wrong — no reasons or reasons don't match the data | Reason says "cheapest" but it's not the cheapest |

---

## Composite Score Calculation

```
composite = (shortlist_quality × 0.25) + (diversity × 0.20) + (completeness × 0.20) + (presentation × 0.15) + (reasoning × 0.20)
```

**Score interpretation:**
- 4.0-5.0: Excellent — ship as-is
- 3.0-3.9: Good — minor improvements possible
- 2.0-2.9: Needs work — review before sending to customer
- 1.0-1.9: Fail — do not send, investigate root cause

---

## Golden Test Cases

### Test Case 1: Standard (1 SKU, clear ranking)

**Input:** SR with 1,500+ products for a common category (e.g., water bottles). Clear veto specs, reasonable MOQ.
**Expected:** 5-7 diverse options, all veto-compliant, FOB correct, clean PDF.
**Pass criteria:** All gates pass, composite score >= 4.0.

### Test Case 2: Sparse (few products)

**Input:** SR with < 25 products for a niche category. Most fail veto specs. ~5-8 survive.
**Expected:** All survivors included. `limited_pool: true` in metadata. No diversity rules enforced.
**Pass criteria:** All gates pass, no crash on low product count, composite >= 3.0.

### Test Case 3: Multi-SKU

**Input:** SR with 3 SKUs, different product categories. Each has separate sourcing results.
**Expected:** Independent shortlist per SKU. Option counts scaled (up to 5 per SKU for 3 SKUs).
**Pass criteria:** All gates pass per SKU, each SKU has independent selections, composite >= 3.5.

### Test Case 4: Price Range Products

**Input:** SR where 40% of products have price ranges ("1.50-2.80") instead of single prices.
**Expected:** Range products handled correctly (use midpoint or lower bound for scoring, mark appropriately).
**Pass criteria:** Gates pass, no crash on ranges, pricing displayed consistently.

### Test Case 5: Zero Survivors (Escalation)

**Input:** SR where all products fail veto specs or have relevance < 2.
**Expected:** Fallback relaxation attempted. If still zero: GL escalation generated with context, no customer-facing quotation.
**Pass criteria:** Gate 3 (metadata hygiene) still passes (no leaks in escalation message), escalation includes filter statistics.

---

## Escalation Thresholds (Score-Based)

| Condition | Action |
|-----------|--------|
| Any binary gate fails | **Block** — do not send to customer. Fix and re-run. |
| Composite score < 2.0 | **Escalate** — flag for PM/GL review before sending |
| Shortlist quality < 2 | **Investigate** — selection logic may be flawed |
| Completeness < 2 | **Block** — too many data gaps for customer delivery |
| > 50% options have missing images | **Flag** — functional but poor experience |

---

## Reliability Notes

- **LLM scoring variance:** If using an LLM to score test cases, run each case 3x and take the median. LLM judges can vary by +-1 point across runs.
- **Don't average away disagreement:** If shortlist quality scores 5 and diversity scores 2, the problem is real — don't let the 3.4 composite mask it.
- **Eval on real data:** Run eval on actual sourcing API responses, not synthetic data. Edge cases in real data are what matter.
- **Update golden cases quarterly:** As product categories and API responses evolve, golden test cases may need refreshing.
