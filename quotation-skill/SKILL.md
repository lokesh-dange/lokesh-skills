# Quotation Bot — Non-Custom SR Quotation (Workflow 1)

---

# Part 1: Human Context & Business Logic

## 1. Objective

Define the Quotation Bot skill for generating customer-facing quotations from sourcing results when no product customization is required.

The system should:
- Receive raw sourcing results (~1,500 products) from the Sourcing Logic API
- Shortlist the best 3-10 products based on price, specs, MOQ fit, and supplier quality
- Calculate FOB prices (base price + 10% Sourcy margin)
- Assemble a professional quotation in PDF and structured JSON
- Ensure no internal metadata (supplier names, raw prices, product URLs) leaks to the customer

---

## 2. Business Problem

After sourcing logic finds products for a customer's sourcing request, a human GL currently:
- Manually reviews 30-40+ products from sourcing results
- Decides which products to include in the quotation
- Calculates FOB prices with margin
- Creates a quotation document
- Sends it to the customer

### Current pain today

- **Slow:** Manual quotation creation takes hours per SR
- **Inconsistent:** Different GLs apply different selection criteria and formatting
- **Bottleneck:** GL bandwidth limits how many SRs get quoted per day
- **No audit trail:** Selection reasoning is not recorded

---

## 3. Scope

### In scope

- Non-custom sourcing requests (Workflow 1: Sourcing Logic → Quotation Bot → Customer)
- Product shortlisting from raw sourcing API results
- FOB price calculation (base price + 10% sourcing margin)
- Quotation assembly in 2 formats: PDF + structured JSON
- Single-SKU and multi-SKU sourcing requests
- Quotation ID generation and metadata tracking

### Out of scope

- Custom sourcing requests (Workflow 2 — requires Supplier Bot data merge)
- Re-quotation / revision workflow (Workflow 3 — triggered by Brain after price negotiation)
- Logistics / shipping cost estimation (DDP pricing)
- Inbound logistics cost (factory → Sourcy warehouse)
- Supplier conversation or negotiation
- Customer communication (handled by Concierge / Activation Bot)

---

# Part 2: Engineering Handoff (The Agentic Skill Spec)

## 4. One-line Description

> This skill generates a customer-facing quotation from sourcing results for non-custom SRs. It is triggered when Sourcing Logic completes product search for a non-customized sourcing request. It returns a quotation in PDF, text, and interactive format with shortlisted product options and FOB pricing.

---

## 5. Trigger

This skill is triggered when:
- Sourcing Logic completes a batch sourcing workflow for a non-custom SR (`needs_customization === false`)
- Brain requests a quotation for an SR that has completed sourcing
- A system process polls for completed sourcing runs and initiates quotation generation

### Routing note
- Route here ONLY when sourcing results are available AND the SR does not require customization
- Do NOT route here if the SR requires customization (that's Workflow 2 — needs Supplier Bot first)
- Do NOT route here for re-quotation requests (that's Workflow 3 — needs Brain orchestration)

---

## 6. Preconditions

This skill can only run if:
- SR ID exists and is valid
- Sourcing Logic has completed (batch workflow status = "success")
- Sourcing results are available via the S3 results file (run_id exists)
- Customer data is available from S-Cube (company name, delivery country at minimum)

If any precondition is missing:
- Missing sourcing results → return error: "Sourcing not yet complete for SR {sr_id}"
- Missing customer data → proceed with SR country as fallback, flag "Delivery address to be confirmed"
- Missing SR ID → cannot proceed, return error

---

## 7. Input Contract

### Required Inputs

| Field | Source | Notes |
|-------|--------|-------|
| `sr_id` | System / trigger | The sourcing request ID (e.g., "4036") |
| `run_id` | API 1 response | UUID linking to S3 results file |
| `products` | API 2 (S3 JSON) | Raw product array (~1,500 items). See [raw-data-transformation.md](references/raw-data-transformation.md) for field mapping |
| `veto_specs` | API 2 → `input_data.specs.veto_specs` | Hard elimination criteria |
| `re_rank_specs` | API 2 → `input_data.specs.re_rank_specs` | Soft ranking preferences |
| `customer_quantity` | API 2 → `input_data.original_requirement.target_quantity` | Customer's desired order quantity |
| `customer.company_name` | S-Cube | Customer company name |
| `customer.delivery_address.country` | S-Cube | Delivery country (for quotation ID and metadata) |
| `customer.delivery_address.country_code` | S-Cube | ISO 2-letter country code |

### Optional Inputs

| Field | Source | Notes |
|-------|--------|-------|
| `customer.delivery_address.city` | S-Cube | Delivery city |
| `customer.contact_name` | S-Cube | Contact person |
| `target_price_usd` | API 2 → `input_data.original_requirement.target_price` | Customer's budget — CONFIDENTIAL, never expose |
| `exchange_rate` | System config | USD/CNY rate. Default: 7.20 |

### Missing Data Handling

| Field | What happens if missing |
|-------|------------------------|
| `products` | Cannot proceed — error |
| `customer.company_name` | Use "Customer" as placeholder, flag for GL review |
| `customer.delivery_address` | Use SR country code, add "Delivery address to be confirmed" |
| `target_price_usd` | Proceed without — does not affect quotation (used only for internal scoring context) |
| `exchange_rate` | Use default 7.20, add currency note in metadata |

---

## 8. Systems / Source of Truth

| System | What this skill reads | What this skill writes |
|--------|----------------------|----------------------|
| Sourcing Logic API (Mastra) | Run ID, workflow status | Nothing |
| S3 Data Lake | Raw product results, specs, SR context | Nothing |
| S-Cube | Customer data, SR metadata | Quotation record (quotation_id, date, status) |
| Internal quotation store | Previous quotation sequence numbers (for ID generation) | New quotation record with all metadata |

---

## 9. Decision Layer

### Primary Goal

Produce a high-quality, customer-ready quotation that presents the best available product options with accurate FOB pricing, giving the customer enough variety and information to make a purchasing decision.

### Operating Principles

1. **Quality over quantity** — A quotation with 5 excellent options beats 10 mediocre ones. Shortlisting should be aggressive on quality.
2. **Diversity matters** — Spread options across price tiers and suppliers. Don't cluster all options at the same price point.
3. **Customer sees FOB only** — All internal data (supplier names, raw prices, product URLs, margin calculations) is strictly hidden from customer-facing outputs.
4. **Catalog prices are confirmed** — In non-custom workflow, supplier-listed base prices are treated as confirmed. FOB = base price × 1.10.
5. **Proceed over perfection** — Generate a quotation even with imperfect data. Flag issues in metadata rather than blocking.

### Resolution Logic

- When sourcing results have 1,000+ products → run full shortlisting pipeline (Stages 0-4)
- When sourcing results have < 20 products → skip diversity rules, include all viable options
- When zero products survive shortlisting → trigger fallback (relax filters progressively), generate quotation with best available, add "limited options" note
- When customer data is incomplete → proceed with available data, flag gaps in metadata for GL follow-up
- When `customer_quantity` is 0 or missing → **default to 100 units per SKU**, set `"quantity_defaulted": true` in metadata
- When product unit may not match SR unit (e.g., fabric per-meter vs "pcs") → proceed but add `"unit_warning"` in metadata for GL review

### Decision Guardrails

- The skill MUST NOT reveal `supplier_id`, `supplier_name`, `product_url`, `supplier_price_usd`, or `platform` in any customer-facing output
- The skill MUST NOT proceed if zero products exist after transformation (no sourcing results = error, not empty quotation)
- The skill MUST include at least 1 price-leader option per SKU when available
- The skill MUST apply the 10% sourcing margin consistently to all FOB prices
- The skill MUST generate a quotation ID in format `#YYYYMMDD/SR_ID/COUNTRY_CODE/SEQUENCE`
- The skill SHOULD prefer supplier diversity over marginal score differences
- The skill SHOULD NOT include products that fail veto specs, even if they have high relevance scores
- If all products have relevance_score < 2, the skill must escalate to GL rather than generating a low-quality quotation

---

## 10. Tools

| Tool | Use when | Input | Output |
|------|----------|-------|--------|
| **Raw Data Transformation** | Always (first step) | Raw API products array | Cleaned, USD-converted product records. See [raw-data-transformation.md](references/raw-data-transformation.md) |
| **FOB Price Calculation** | After shortlisting | `unit_price_usd` per product | `fob_price_usd = unit_price_usd × 1.10`. See [pricing-logic.md](references/pricing-logic.md) |
| **Quotation Assembly** | After FOB calculation | Selected products with FOB prices, customer data, SR metadata | Complete quotation JSON with all metadata |
| **Quotation Presentation** | After assembly | Quotation JSON | PDF file + structured JSON output |

### PDF Generation (Quotation Presentation Tool)

**Approach:** HTML-to-PDF via Playwright (headless Chromium). The Jinja2 HTML template uses Tailwind CSS via CDN with the Curated Conduit design system (Sourcy brand colors, Manrope/Inter typography, surface layering).

**Files:**
- `scripts/quotation-template.html` — Jinja2 + Tailwind template matching the Stitch prototype
- `scripts/generate_quotation_pdf.py` — Python script: JSON → HTML (Jinja2) → PDF (Playwright)

**Usage:**
```bash
python scripts/generate_quotation_pdf.py --input quotation_data.json --output quotation.pdf
# Debug HTML: --html-only flag outputs rendered HTML instead of PDF
```

**Dependencies:** `jinja2`, `playwright` (+ `playwright install chromium`)

**Output:** 2-page A4 PDF. Page 1 = hero + summary cards + product options. Page 2 = 7 T&C clauses + approval block + signatures.

**Dynamic capabilities:**
- Multi-SKU support (continuation pages for overflow)
- Estimated total as clean rounded range (e.g., "$20K — $31K")
- Supplier count computed from unique supplier_ids
- Heading auto-generated from SKU descriptions
- Missing image placeholders
- Configurable T&C clauses (7 defaults, overridable via input JSON)

### Sub-Skills (LLM Judgment Points)

| Sub-Skill | Use when | Input | Output |
|-----------|----------|-------|--------|
| **Product Shortlisting** | Always (core selection) | Transformed products, veto/re-rank specs, customer quantity | 3-10 selected products with selection reasoning. See [product-shortlisting-logic.md](references/product-shortlisting-logic.md) |

### Execution Rules

- Tools execute sequentially: Transform → Shortlist → FOB Calc → Assemble → Present
- If any tool errors, log the error and attempt to proceed with available data
- Product Shortlisting is the only LLM decision point — all other tools are deterministic

---

## 11. Output Contract

### Structured Output (Internal — JSON)

Complete quotation metadata including all internal fields. Consumed by Brain, GL dashboard, and system records.

```json
{
  "quotation_id": "#20260409/4036/ID/0001",
  "quotation_type": "initial",
  "date": "2026-04-09",
  "valid_till": "2026-04-24",
  "sr_id": "4036",
  "customer": { "name": "...", "address": "...", "country": "..." },
  "skus": [{
    "sku_number": 1,
    "description": "Custom drink cup",
    "options": [{
      "option_label": "Supplier A",
      "supplier_id": "internal-only",
      "supplier_name": "internal-only",
      "product_id": "internal-only",
      "product_url": "internal-only",
      "platform": "internal-only",
      "image_url": "https://...",
      "specs": { "material": "...", "capacity": "..." },
      "fob_price_usd": 2.18,
      "supplier_price_usd": 1.98,
      "price_confirmed": true,
      "moq": 200,
      "moq_unit": "pcs",
      "lead_time_days": null,
      "remarks": "...",
      "selection_reason": "Price leader — lowest FOB"
    }]
  }],
  "metadata": {
    "products_received": 1534,
    "products_after_filters": 287,
    "products_selected": 7,
    "exchange_rate": 7.20,
    "shortlisting_weights": { "relevance": 0.30, "spec_match": 0.25, "price": 0.20, "moq": 0.15, "supplier": 0.10 },
    "weight_adjustments": "none",
    "has_estimated_pricing": false,
    "limited_pool": false
  }
}
```

### Customer-Facing Output (PDF)

See [pricing-logic.md](references/pricing-logic.md) for price display rules and [terms-and-conditions.md](references/terms-and-conditions.md) for T&C content.

**Page 1 — Quotation Content:**
- Header: Sourcy logo, contact info, "Initial Quotation" label
- Quotation metadata: ID, date, valid-till (issue date + 15 days), terms ("Payment Upon Order")
- Customer block: company name, delivery address
- Per-SKU options table: Option (Supplier A/B/C) | Image | Key Specs | FOB Price (USD) | MOQ | Remarks
- Footer: shipping disclaimer, AI-generated disclaimer

**Page 2 — Terms & Conditions:**
- 9 clauses from [terms-and-conditions.md](references/terms-and-conditions.md)

### Customer-Facing Output (JSON)

Structured data mirroring the PDF content. Same fields visible to the customer — no internal metadata. Consumed by downstream systems (Concierge Bot, Brain, customer portal).

```json
{
  "quotation_id": "#20260413/4036/ID/0001",
  "date": "2026-04-13",
  "valid_till": "2026-04-28",
  "customer": {
    "company_name": "Aura Lifestyle Group",
    "delivery_country": "Indonesia"
  },
  "account_manager": {
    "name": "Michael Angaa",
    "title": "Sourcy's Account Manager"
  },
  "skus": [{
    "sku_number": 1,
    "description": "Insulated Travel Tumbler",
    "options": [{
      "option_label": "Option A",
      "product_name": "Classic Matte Black",
      "image_url": "https://...",
      "specs": { "material": "304 Stainless Steel", "capacity": "500ml" },
      "fob_price_usd": 8.50,
      "price_confirmed": true,
      "moq": 500,
      "moq_unit": "pcs",
      "remarks": "Double wall vacuum insulation. Fingerprint resistant."
    }]
  }],
  "summary": {
    "supplier_count": 5,
    "lead_time_days": 30,
    "estimated_total_min": 20000,
    "estimated_total_max": 31000
  }
}
```

**Excluded from customer JSON:** `supplier_id`, `supplier_name`, `product_url`, `platform`, `supplier_price_usd`, `selection_reason`, all internal metadata.

### State Update

- Write quotation record to S-Cube / internal store
- Log quotation generation event with metadata

---

## 12. Success Path

**Condition:**
- Sourcing results available with > 0 products after transformation
- At least 3 products survive shortlisting per SKU

**System Behavior:**
1. Fetch sourcing results via API 1 → API 2
2. Transform raw products to clean format
3. Run shortlisting pipeline (filter → score → select)
4. Calculate FOB prices for selected products
5. Assemble quotation with metadata
6. Generate PDF + JSON outputs
7. Store quotation record

**Output:**
- Customer gets quotation PDF
- System gets structured JSON (customer-facing + internal metadata)
- Brain/GL can access internal metadata via JSON

---

## 13. Failure Path

**Condition:**
- Zero products survive shortlisting after all fallback relaxations

**System Behavior:**
1. Log shortlisting failure with filter statistics (how many eliminated at each stage)
2. Generate a metadata-only record (no customer-facing quotation)
3. Escalate to GL with context: SR details, filter results, what was tried

**Output:**
- Customer gets nothing (GL handles manually)
- GL gets escalation: "Quotation generation failed for SR {sr_id} — {reason}. {N} products received, {M} survived filters, zero met selection criteria."
- System records failure event

---

## 14. Escalation Rules

**Escalate to GL / human when:**
- Zero products survive shortlisting (after fallback relaxations)
- All surviving products have relevance_score < 2
- Customer data is entirely missing (no company name AND no delivery country)
- FOB calculation produces prices that seem unreasonable (e.g., all options > $100/unit for a commodity product)

**Do NOT escalate when:**
- Fewer than target options survive (e.g., 2 instead of 5) — proceed with available
- Some products have missing specs — proceed, note in remarks
- Customer delivery address is incomplete — use country, flag for follow-up
- Exchange rate unavailable — use default 7.20

**Escalation output must include:**
- SR ID and product description
- How many products were received vs survived each filter stage
- What fallback relaxations were attempted
- Recommended next step (manual review / re-run sourcing / contact customer)

---

## 15. Gotchas

- **Never reveal supplier identity to customer** — Use "Supplier A", "Supplier B" labels. Internal metadata (supplier_id, supplier_name, product_url, platform) exists only in JSON.
- **Never reveal raw supplier prices** — Customer sees only FOB price (with margin baked in). `supplier_price_usd` is internal only.
- **Never reveal Sourcy margin** — The 10% margin is confidential. Don't show "base price + margin" breakdowns.
- **Don't cluster options at same price** — If 5 options are all within $0.10, the quotation lacks useful variety. Apply diversity selection.
- **Don't include veto-failing products** — Even if a product has relevance_score 5, if it fails a veto spec (e.g., wrong material), it must be excluded.
- **Don't treat missing spec as failed spec** — If a veto spec wasn't evaluated for a product (no entry in spec_analysis), treat as unknown, not failed.
- **Price outliers are usually data errors** — A product at 10x the median price is almost certainly wrong category or premium variant. Filter it.
- **MOQ "0" or "1" is usually sample pricing** — These may have inflated unit prices. Include only if no better options exist.
- **Chinese titles are internal reference** — Never show `title_origin` to customer. Use English `title` only.
- **Quotation validity = 15 days** — From issue date. Non-negotiable in V1.
- **Don't auto-send quotation** — Generate and store. Delivery to customer is handled by Concierge/Activation Bot.

---

## 16. Examples

### Example 1 — Standard case (1 SKU, clear ranking)

**Input:** SR 4036 — "Custom drink cup", 10,000 units, non-custom. Sourcing returns 1,534 products.

**What happens:**
1. Transform: 1,534 → 1,520 valid (14 had no price data)
2. Hard filters: relevance < 2 eliminates 800, MOQ > 50,000 eliminates 45, price outliers eliminate 60 → 615 survive
3. Veto filter (must be "cup" category): eliminates 280 → 335 survive
4. Scoring: top products ranked by composite score (relevance 30%, spec match 25%, price 20%, MOQ 15%, supplier 10%)
5. Diversity selection: 7 options chosen — 1 price leader ($0.04 FOB), 1 quality leader (all specs matched, $0.12), 5 mid-range covering 3 price tiers

**Output:** Quotation #20260409/4036/ID/0001 with 7 options, PDF generated.

### Example 2 — Sparse results (few products)

**Input:** SR 4100 — "Custom biodegradable phone case with bamboo back", 500 units, non-custom. Sourcing returns only 23 products (niche category).

**What happens:**
1. Transform: 23 → 22 valid
2. Hard filters: relevance < 2 eliminates 8, veto (must be biodegradable) eliminates 5 → 9 survive
3. Scoring: ranked normally
4. Diversity selection: skip diversity rules (< 10 products). Include all 9.
5. Sanity check passes. Metadata: `"limited_pool": true`

**Output:** Quotation with 9 options. Metadata notes limited supplier diversity.

### Example 3 — Zero survivors (escalation)

**Input:** SR 4200 — "FDA-certified medical grade silicone tubing, 2mm ID", 5,000 units. Sourcing returns 1,200 products.

**What happens:**
1. Transform: 1,200 → 1,180 valid
2. Hard filters: relevance < 2 eliminates 950 (most are general silicone, not medical grade)
3. Veto filter (must be FDA-certified): eliminates remaining 220 → 10 survive
4. MOQ filter (> 25,000 eliminates products): 8 eliminated → 2 survive
5. Both survivors have relevance_score 2 (marginal)
6. Fallback: relax MOQ to 10x → 4 products. Still low quality.
7. All have relevance_score < 3 → escalate

**Output:** No quotation generated. GL escalation: "4 marginal products found for medical-grade silicone tubing. All relevance scores below 3. Recommend manual sourcing or re-running with broader search terms."

---

## 17. Eval Criteria

**A run is correct if it:**
- Excludes all products that fail veto specs
- Calculates FOB as `unit_price_usd × 1.10` correctly for every option (within $0.01 rounding)
- Hides all internal metadata from customer-facing outputs (PDF, text, interactive)
- Includes at least 3 diverse options per SKU (when available)
- Generates a valid quotation ID in format `#YYYYMMDD/SR_ID/CC/SEQUENCE`
- Produces all 3 output formats (PDF, text, JSON) without errors
- Records selection reasoning per product

**A run is incorrect if it:**
- Includes a product that definitively fails a veto spec
- Exposes supplier_name, supplier_id, product_url, supplier_price_usd, or platform in customer output
- Calculates FOB incorrectly (wrong margin, wrong currency conversion)
- Produces a quotation with duplicate suppliers in the same SKU
- Generates a quotation with zero options and no escalation
- Includes a product with no price data

---

## 18. Open Questions

1. **Multi-SKU API handling** — Does a single sourcing API call return products for all SKUs in an SR, or is there one call per SKU? Current assumption: one call per SR, products are for a single product category.

2. **Interactive quotation hosting** — Where does the web/mobile interface live? Sourcy.ai subdomain? Separate service? Authentication model?

3. **Quotation sequence persistence** — Where is the sequence counter stored for quotation ID generation? Needs a persistent counter per SR to ensure `SEQUENCE` increments correctly.

4. **S-Cube customer data API** — What's the API/method to fetch customer data (company name, delivery address) for a given SR ID? This is a dependency not yet defined.

5. **Lead time** — Catalog data doesn't include lead time. Should quotation show "Lead time: TBD" or omit the field entirely?

6. **Price range products** — Some products have price ranges ("1.50-2.80") instead of single prices. Should we use the midpoint, the lower bound, or show a range in the quotation?

---

## References

| Document | What it covers |
|----------|---------------|
| [references/raw-data-transformation.md](references/raw-data-transformation.md) | API field mapping, currency conversion, data cleaning |
| [references/product-shortlisting-logic.md](references/product-shortlisting-logic.md) | 4-stage shortlisting pipeline (filter → score → select → validate) |
| [references/pricing-logic.md](references/pricing-logic.md) | FOB calculation, margin rules, confirmed vs estimated pricing |
| [references/input-output-schema.md](references/input-output-schema.md) | Full JSON schemas for input/output contracts |
| [references/terms-and-conditions.md](references/terms-and-conditions.md) | 9 T&C clauses for quotation Page 2 |
| [references/eval-rubrics.md](references/eval-rubrics.md) | Detailed evaluation framework with scoring dimensions |
| [references/agent-interfaces.md](references/agent-interfaces.md) | Upstream/downstream interface contracts |
| `_archive/` | Deprecated interface design docs (moved 2026-04-14) |
