---
date: 2026-04-13
source: Lokesh brainstorm session — PDF quotation content design
prototype: /Users/lokesh/Downloads/stitch_sourcy_quotation_interface/
status: draft — awaiting Stitch revision
---

# PDF Quotation — Content Brainstorm & Design Changes

## Prototype Assessment

The Stitch prototype is a 2-page PDF with strong editorial design (Curated Conduit theme). Design, color palette (coral + warm neutrals), typography (Manrope headlines + Inter body), and surface layering are production-ready. This document focuses on **content changes only** — the visual system stays.

---

## 1. Terms & Conditions: Clause Audit

### Current prototype has 5 clauses:

| # | Prototype Clause | Maps to Original 9? |
|---|-----------------|---------------------|
| 01 | Quotation Validity | Yes — original #7 |
| 02 | Payment Structures (40/60 split) | **NEW** — not in original 9 |
| 03 | Quality Assurance (2.5 AQL) | **NEW** — not in original 9 |
| 04 | Lead Times & Logistics | Yes — original #8 (condensed) |
| 05 | Intellectual Property | **NEW** — not in original 9 |

### Missing from original 9 clauses:

| Original # | Clause | Keep / Drop / Merge | Reasoning |
|-----------|--------|---------------------|-----------|
| 1 | Pricing Adjustments Based on Order Quantity | **Merge into 02 (Payment)** | Critical — customer needs to know prices shift with quantity changes |
| 2 | Product Availability | **Drop** | Low value in AI-generated quotation — availability is real-time, stating it in T&C adds no protection |
| 3 | Product Images and Descriptions | **Keep as new clause** | Important disclaimer — images are reference only. Prevents disputes over color/finish variance |
| 4 | Free Consolidation Service | **Drop** | Nice-to-know but not a legal term. Can be mentioned in remarks per option or in a "What's Included" section on Page 1 instead |
| 5 | Sampling Terms | **Merge into new clause** | Important — sampling is the next step after quotation. Combine with product images disclaimer |
| 6 | Machine Warranty | **Drop** | Not applicable to most SRs (only machinery). Add only when SR is machinery category |
| 7 | Quotation Validity | Already in prototype as #01 | ✓ |
| 8 | Lead Time and Delivery Delays | Already in prototype as #04 | ✓ |
| 9 | Client Responsibilities | **Keep as new clause** | Important — client must provide import cert requirements, accurate delivery details |

### Proposed 7 clauses for the PDF:

| # | Clause | Content Summary |
|---|--------|----------------|
| **01** | **Quotation Validity** | Valid 15 days. Pricing/availability may change after. Must re-confirm expired quotes. *(from prototype)* |
| **02** | **Pricing & Payment** | 40/60 deposit structure. Prices based on quoted MOQ — lower qty = higher price, higher qty = possible discount. Prices change if specs/qty/delivery change. *(merge prototype #02 + original #1)* |
| **03** | **Product Representations** | Images/visuals are reference only. Final products may vary in color, finish, packaging. Sampling recommended before bulk order. Sample costs quoted separately, typically 1-2 pieces per SKU. *(merge original #3 + #5)* |
| **04** | **Quality Assurance** | 2.5 AQL standard. Third-party inspection available at buyer's expense. *(from prototype)* |
| **05** | **Lead Times & Logistics** | Estimates based on current factory capacity. Not liable for delays from customs, maritime, force majeure. Regular updates provided. *(from prototype)* |
| **06** | **Client Responsibilities** | Client provides accurate delivery details, consignee info, contact numbers. Must inform of import certification requirements (FDA, CE, MSDS) in advance — may incur additional cost/delay. *(from original #9)* |
| **07** | **Intellectual Property** | Custom designs developed for this quotation remain client property upon final payment. *(from prototype)* |

**Dropped:** Product Availability (#2), Free Consolidation (#4), Machine Warranty (#6)
**Free Consolidation** can be mentioned as a line item in the hero section or as a remark: "Includes free consolidation from multiple suppliers."

---

## 2. Three Summary Cards — Redesign

### Problem with current cards

- **"Total Items: 2,500 Units"** — Sums all options' quantities. Misleading because customer picks ONE option per SKU, not all of them. The 2,500 is 5 options × 500, which the customer would never order.
- **"Lead Time: 30 Days"** — Reasonable. Keep as-is.
- **"Quote Total: $23,525.00"** — Summing all options is wrong, but showing a price range is valuable. Customer wants to know the ballpark cost at a glance.

### Final card design:

| Card | Icon | Line 1 (label) | Line 2 (value) | Notes |
|------|------|----------------|----------------|-------|
| 1 | `storefront` | **Options Sourced From** | **5 Suppliers** | Count of unique suppliers across all options in the quotation. Builds trust — "we checked 5 suppliers for you." Value is dynamic: "5 Suppliers", "10 Suppliers", etc. |
| 2 | `local_shipping` | **Lead Time** | **30 Days** | Keep from original prototype. If lead time varies across options, show the range (e.g., "20–35 Days") or the most common value. |
| 3 (coral gradient) | `payments` | **Estimated Total** | **$120,000 — $140,000** | Price range calculated as: `lowest_fob × customer_qty` to `highest_fob × customer_qty`. No decimal places. Gives the customer a ballpark without implying a specific commitment. |

### Card calculation logic:

**Card 1 — Options Sourced From:**
```
Count unique supplier_id values across all selected options in the quotation.
Display: "{count} Suppliers"
```

**Card 3 — Estimated Total:**
```
min_total = floor(min_fob_price × customer_quantity)
max_total = ceil(max_fob_price × customer_quantity)
Display: "${min_total} — ${max_total}"
Format: no decimals, use commas for thousands (e.g., "$120,000 — $140,000")
```
If all options have the same FOB price, show a single value: "$125,000"

---

## 3. Hero Section Heading — Multi-SKU Handling

### Current: "Insulated Travel Tumbler Series"

This works for single-SKU or closely related SKUs. For different SKUs, we need dynamic heading logic.

### Proposed heading rules:

| Scenario | Heading | Example |
|----------|---------|---------|
| **1 SKU** | Use the product description directly | "Insulated Travel Tumbler" |
| **Multiple SKUs, same category** | Use category + "Collection" or "Series" | "Drinkware Collection" or "Tumbler Series" |
| **Multiple SKUs, different categories** | Use "Sourcing Proposal" or "Product Quotation" | "Sourcing Proposal for [Company Name]" |
| **Multiple SKUs, 2 categories** | Name both | "Tumblers & Packaging Selection" |

### Subheading (below the main heading):

Always include: `Prepared for [Company Name]. [Brief context from SR description].`

Current prototype already has this pattern — keep it.

---

## 4. Page Structure — Multi-SKU Layout

### Proposed structure:

```
PAGE 1 — HERO + FIRST SKU
┌─────────────────────────────┐
│ Nav bar (Sourcy + QT# + date)│
│                              │
│ Hero heading (dynamic)       │
│ Subheading (customer name)   │
│ Account Executive card       │
│                              │
│ [3 Summary Cards]            │
│                              │
│ ─── SKU 1: Product Name ─── │
│ Option 1                     │
│ Option 2                     │
│ ...up to 5 (or 10 if 1 SKU) │
│                              │
│ Footer + page number         │
└─────────────────────────────┘

PAGE 2+ — CONTINUATION SKUS (if needed)
┌─────────────────────────────┐
│ Nav bar (Sourcy + QT#)       │  ← Simplified nav, no hero
│                              │
│ ─── SKU 2: Product Name ─── │
│ Option 1                     │
│ Option 2                     │
│ ...up to 5                   │
│                              │
│ ─── SKU 3: Product Name ─── │  ← Can fit 2 SKUs per page
│ Option 1                     │      if options are few
│ ...                          │
│                              │
│ Footer + page number         │
└─────────────────────────────┘

LAST PAGE — TERMS & CONDITIONS
┌─────────────────────────────┐
│ Nav bar (Sourcy + "Annex A") │
│                              │
│ Sales Terms & Conditions     │
│ 7 clauses (2-column layout)  │
│                              │
│ Acceptance signature block   │
│ Contact / support info       │
│                              │
│ Footer (© Sotzi Global 2026) │
└─────────────────────────────┘
```

**Key rules:**
- The 3 summary cards appear ONLY on Page 1 (hero section)
- SKU continuation pages have a simplified header (no hero, no cards)
- Each SKU section starts with a section header: `── SKU 1: [Product Name] ──`
- If a SKU's options don't fit on the current page, start it on the next page (don't split a SKU across pages)
- T&C is always the last page

### Options per SKU:

| SR SKU Count | Options per SKU | Total Pages (approx) |
|-------------|----------------|---------------------|
| 1 SKU | Up to 10 | 2 pages product + 1 T&C = 3 |
| 2 SKUs | Up to 5 each | 1-2 pages product + 1 T&C = 2-3 |
| 3+ SKUs | Up to 5 each | 2-3 pages product + 1 T&C = 3-4 |

**Page capacity estimate:** ~5 options fit comfortably per page (at the current card height of ~128px + spacing). 10 options need 2 pages.

---

## 5. Specific Design Changes for Stitch

### Changes to make in the prototype:

**Nav bar:**
- Quotation number format: change `#SQ-2024-089` → `#YYYYMMDD/SR_ID/CC/SEQUENCE` (e.g., `#20260413/4036/ID/0001`)
- Date: change to `Apr 13, 2026`

**Hero heading:**
- Keep "Insulated Travel Tumbler Series" for single-SKU demo
- The subheading company name stays dynamic

**Account Executive card:**
- Change name: `Julian Thorne` → `Michael Angaa`
- Change title: `Global Sourcing Director` → keep or update as needed

**Three summary cards — replace:**
- Card 1: icon `storefront`, label line 1 "Options Sourced From", value line 2 "5 Suppliers"
- Card 2: icon `local_shipping`, label "Lead Time", value "30 Days" (keep from original)
- Card 3 (coral gradient): icon `payments`, label "Estimated Total", value "$120,000 — $140,000" (no decimals, range format)

**Product section header:**
- Change `Product Selection — SKU: ITT-SERIES` → `SKU 1: Insulated Travel Tumbler`
- Simpler, cleaner

**Product option rows:**
- The current design (image + name + price + specs + tags) is great — keep the layout
- Add a subtle option number: "Option A", "Option B" etc. as a small label above each option name (or as a left-side indicator)
- This maps to "Supplier A", "Supplier B" in the quotation schema

**Support portal:**
- Change `support.sourcy.io` → `info@sourceyglobal.com`

**Footer (Page 2 / T&C page):**
- Change `© 2024 Sourcy Sourcing Solutions. All rights reserved.` → `© 2026 Sotzi Global Private Limited. All rights reserved.`

**T&C page:**
- Replace 5 clauses with the proposed 7 clauses (see Section 1 above)
- Keep the 2-column layout — 4 clauses on the left, 3 on the right
- Keep the Acceptance signature block
- Update "Need further clarification?" contact to `info@sourceyglobal.com`
- Working hours: keep `9:00 AM — 6:00 PM HKT`

**Footer (all pages):**
- Change `sourcy.io/portal` → `info@sourceyglobal.com`
- Page numbering: `Page 01 — 03` (dynamic based on total pages)

---

## 6. "Suppliers Sourced" Mention

Resolved via Card 1: "Options Sourced From — 5 Suppliers". This tells the customer Sourcy checked multiple suppliers without revealing identities. The card-level mention is sufficient — don't repeat per-option.

---

## 7. Dynamic PDF Considerations (for future skill creation)

The PDF generation skill must handle these dynamic dimensions:

| Variable | Range | Impact |
|----------|-------|--------|
| SKU count | 1-6+ | Determines pages, heading style, options-per-SKU |
| Options per SKU | 2-10 | Determines page overflow, layout density |
| Option specs | 1-6 fields | Card height varies per option |
| Images | Present / missing | Show placeholder or collapse image area |
| Price type | Confirmed / estimated | Single value vs range with asterisk |
| T&C clauses | 6-7 (may grow) | T&C page layout |

**Page break logic:**
- If remaining page space < 1 option height → start new page
- Never split a SKU section across a page break (start fresh)
- T&C always on its own page (last page)
- Hero + cards + at least 2 options must fit on Page 1

**Content that changes per quotation:**
- Heading (based on SKU category analysis)
- Customer name and delivery info
- Account executive name/photo
- Summary card values
- All option data (images, specs, prices, MOQ, remarks)
- Quotation ID, date, validity date
- T&C clause 6 (Machine Warranty) — conditionally included for machinery SRs

---

## 8. Next Steps

1. **Lokesh updates Stitch prototype** with the changes from Section 5
2. **Lokesh shares updated prototype** for final review
3. **Create PDF generation skill** — adapt the Anthropic PDF skill to generate this layout from quotation JSON data, handling all dynamic dimensions from Section 7
