# Agent Interfaces — Quotation Bot (Workflow 1)

How the Quotation Bot communicates with upstream and downstream agents/systems.

---

## Shared Return Fields

Every interface response from Quotation Bot includes:

| Field | Type | Description |
|-------|------|-------------|
| `status` | string | `"success"` / `"partial"` / `"failed"` / `"escalated"` |
| `summary` | string | One-line description of what happened |
| `quotation_id` | string or null | Generated quotation ID (null if failed) |
| `key_findings` | array | Notable observations (e.g., "limited supplier diversity", "all options under target price") |
| `open_questions` | array | Unresolved issues requiring human input |
| `recommended_next_step` | string | What should happen next |

---

## Upstream: Sourcing Logic → Quotation Bot

### Purpose

Sourcing Logic provides the raw product pool from which the Quotation Bot selects and prices options.

### When to activate

- Sourcing Logic batch workflow completes with `status: "success"`
- SR does not require customization (`needs_customization === false`)

### What gets passed

| Field | Source | Notes |
|-------|--------|-------|
| `sr_id` | Workflow trigger | Sourcing request ID |
| `run_id` | API 1 response → `result[0].run_id` | UUID for S3 results file |
| `products` | API 2 (S3 JSON) → `[0].products` | Raw product array (~1,500 items) |
| `veto_specs` | API 2 → `[0].input_data.specs.veto_specs` | Hard elimination criteria |
| `re_rank_specs` | API 2 → `[0].input_data.specs.re_rank_specs` | Soft ranking preferences |
| `original_requirement` | API 2 → `[0].input_data.original_requirement` | SR context (title, description, quantity, target price, customization flags) |
| `sourcing_type` | API 2 → `[0].input_data.sourcing_type` | `"specific"` for non-custom |

### What Quotation Bot does NOT receive from Sourcing Logic

- Customer data (company name, delivery address) — must be fetched from S-Cube separately
- Segment data (product groupings) — may be available in future; currently not in API response
- Historical quotation data (for sequence numbering) — must be fetched from quotation store

### Success looks like

- Products array has > 0 entries
- Veto specs and re-rank specs are present and well-formed
- Original requirement includes quantity and title at minimum

---

## Upstream: S-Cube → Quotation Bot

### Purpose

S-Cube provides customer data and SR metadata not available in the sourcing API.

### What gets read

| Field | S-Cube Source | Required |
|-------|-------------|----------|
| `customer.company_name` | SR record → customer profile | Yes |
| `customer.contact_name` | SR record → customer profile | No |
| `customer.contact_email` | SR record → customer profile | No |
| `customer.delivery_address` | SR record → delivery details | Yes (country at minimum) |
| `sr_created_date` | SR record | No |

### Missing data handling

| Missing | Fallback |
|---------|----------|
| Company name | Use "Customer" placeholder, flag for GL |
| Delivery address | Use country from SR, add "to be confirmed" note |
| Contact info | Omit from quotation (not displayed to customer) |

---

## Downstream: Quotation Bot → Brain

### Purpose

Brain receives the completed quotation metadata for orchestration, tracking, and potential downstream actions (re-quotation, customer communication routing).

### What gets passed

| Field | Description |
|-------|-------------|
| `quotation_id` | Generated quotation ID |
| `quotation_type` | `"initial"` |
| `sr_id` | Sourcing request ID |
| `status` | `"success"` / `"partial"` / `"escalated"` |
| `skus` | Full SKU array with all options (including internal metadata) |
| `metadata` | Products received/filtered/selected counts, weights used, flags |
| `summary` | One-line outcome |
| `recommended_next_step` | Typically `"deliver_to_customer"` or `"gl_review"` |

### Brain uses this to

- Route quotation to customer via Concierge / Activation Bot
- Track quotation status in SR lifecycle
- Store for reference if re-quotation is requested later
- Dashboard visibility for GL

### Success looks like

- Quotation has at least 1 SKU with at least 1 option
- All options have valid FOB prices
- Status is `"success"` or `"partial"` (not `"failed"`)

---

## Downstream: Quotation Bot → Customer (via Concierge / Activation Bot)

### Purpose

The customer receives the quotation through their preferred channel.

### What gets passed

**Customer-facing outputs only — ALL internal metadata stripped.**

| Output | Format | Channel |
|--------|--------|---------|
| Interactive link | URL (`sourcy.ai/q/{id}`) | WhatsApp, email, chat |
| PDF attachment | File | Email, WhatsApp attachment |
| Text table | Markdown text | WhatsApp message, chat message |

### What the customer NEVER sees

- Supplier ID, supplier name, supplier company
- Product URL, product ID
- Platform (1688 / Alibaba)
- Raw supplier price (before margin)
- Exchange rate
- Selection reasoning
- Shortlisting metadata

### Delivery routing

Concierge / Activation Bot decides which format to send based on:
- Customer's channel (WhatsApp → text + PDF + link; email → PDF + link)
- Customer's preference (if known)

Quotation Bot generates all formats. Delivery bot selects which to send.

---

## Downstream: Quotation Bot → GL Dashboard (Escalation)

### Purpose

When quotation generation fails or produces low-quality results, GL receives an escalation.

### When triggered

- Zero products survive shortlisting (after fallback relaxation)
- All surviving products have `relevance_score < 2`
- Composite eval score < 2.0 (if auto-eval runs)

### What gets passed

| Field | Description |
|-------|-------------|
| `sr_id` | Sourcing request ID |
| `escalation_type` | `"no_viable_products"` / `"low_quality"` / `"missing_data"` |
| `context` | SR description, customer info |
| `filter_statistics` | Products at each pipeline stage (received → filtered → scored → selected) |
| `fallback_attempts` | What relaxations were tried |
| `recommended_action` | `"manual_sourcing"` / `"broaden_search"` / `"contact_customer"` |

### Success looks like

- GL has enough context to take action without re-investigating
- Escalation includes specific numbers (not "some products were filtered")
- Recommended action is actionable

---

## Internal Tool Contracts

### Raw Data Transformation Tool

```
Input:  { products: RawProduct[], exchange_rate?: number }
Output: { transformed: CleanProduct[], errors: TransformError[], stats: { total, valid, invalid } }
```

### FOB Price Calculation Tool

```
Input:  { unit_price_usd: number }
Output: { fob_price_usd: number, margin_applied: 0.10 }
```

Follows rules in [pricing-logic.md](pricing-logic.md).

### Quotation Assembly Tool

```
Input:  { selected_products: Product[], customer: Customer, sr: SourcingRequest, quotation_sequence: number }
Output: { quotation: QuotationJSON, quotation_id: string }
```

### Quotation Presentation Tool

```
Input:  { quotation: QuotationJSON, formats: ["pdf", "text", "interactive"] }
Output: { pdf_path: string, text_output: string, interactive_data: CustomerFacingJSON }
```

---

## Interface Selection Guide

| Situation | Who to activate |
|-----------|----------------|
| Sourcing complete, non-custom SR | → **Quotation Bot** (this skill) |
| Sourcing complete, custom SR | → Supplier Bot first, then Quotation Bot (Workflow 2 — future) |
| Customer requests price reduction | → Brain → Supplier Bot → Quotation Bot (Workflow 3 — future) |
| Quotation generated, ready to send | → Concierge / Activation Bot (delivery) |
| Quotation failed, needs human | → GL Dashboard (escalation) |
| Customer asks about quotation details | → Concierge Bot (reads quotation metadata) |
