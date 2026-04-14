> **DEPRECATED (2026-04-13):** Interactive UI dropped per grooming call. PDF + JSON are the only output formats. This document is kept for design history reference only.

# Quotation Interface Spec

Design specification for the customer-facing quotation presentation layer. The Quotation Bot produces one quotation data object (JSON); the presentation layer renders it in 3 formats.

---

## Three Output Formats

| Format | Channel | Primary Use | Priority |
|--------|---------|-------------|----------|
| **Interactive web/mobile** | Shareable link (browser) | Primary delivery — 90% mobile traffic | P0 (new) |
| **PDF** | Email attachment, download | Formal archival, offline sharing | P0 (exists) |
| **Text/table** | WhatsApp, chat, SMS | Quick reference in conversation | P1 (exists) |

All three formats render from the same quotation JSON. The customer-facing subset only — no internal metadata.

---

## Format 1: Interactive Web/Mobile (NEW)

### Design Principles

- **Mobile-first** — 90% of Sourcy's traffic comes from mobile devices. Design for thumb navigation on a 375px viewport first, enhance for tablet and desktop.
- **Image-forward** — Product images are the primary visual element. Buyers are visual — they scan images before reading specs.
- **Compare-friendly** — Buyers evaluate options side-by-side. Enable comparison without requiring them to remember.
- **Action-oriented** — Every option has a clear "next step" action.

### Page Structure

```
┌─────────────────────────────┐
│  Sourcy Logo    Valid till   │  ← Sticky header
│  Quotation #...             │
├─────────────────────────────┤
│  Customer: [Company Name]   │
│  Delivery: [City, Country]  │
├─────────────────────────────┤
│                             │
│  ━━━ SKU 1: [Description] ━━│
│                             │
│  ┌───────────────────────┐  │
│  │  [Product Image]      │  │  ← Swipeable card
│  │  Supplier A           │  │
│  │  Key: 304 SS, 500ml   │  │
│  │  FOB: $1.96/unit      │  │
│  │  MOQ: 200 pcs         │  │
│  │  [Interested] [Sample] │  │
│  └───────────────────────┘  │
│                             │
│  ┌───────────────────────┐  │
│  │  [Product Image]      │  │  ← Next card
│  │  Supplier B           │  │
│  │  ...                  │  │
│  └───────────────────────┘  │
│                             │
│  [Compare Selected (2)]     │  ← Floating button
│                             │
├─────────────────────────────┤
│  ━━━ SKU 2: [Description] ━━│  ← If multi-SKU
│  ...                        │
├─────────────────────────────┤
│  Disclaimers                │
│  [Download PDF]             │
│  Terms & Conditions         │
└─────────────────────────────┘
```

### Product Option Card (Mobile)

Each option is a full-width card:

```
┌─────────────────────────────────┐
│  ┌──────────┐                   │
│  │          │  Supplier A       │
│  │  IMAGE   │  $1.96/unit       │
│  │          │  MOQ: 200 pcs     │
│  └──────────┘                   │
│                                 │
│  Material: 304 stainless steel  │
│  Capacity: 500ml                │
│  Insulation: Double wall vacuum │
│                                 │
│  Remarks: Super factory. 48h   │
│  shipping available.            │
│                                 │
│  ┌──────────┐ ┌───────────────┐ │
│  │Interested│ │Request Sample │ │
│  └──────────┘ └───────────────┘ │
│                                 │
│  ☐ Add to comparison            │
└─────────────────────────────────┘
```

### Compare Mode

When 2-3 options are checked for comparison:

```
┌──────────┬──────────┬──────────┐
│ Supp. A  │ Supp. B  │ Supp. C  │
├──────────┼──────────┼──────────┤
│ [Image]  │ [Image]  │ [Image]  │
├──────────┼──────────┼──────────┤
│ $1.96    │ $1.54    │ $2.42    │
├──────────┼──────────┼──────────┤
│ 200 pcs  │ 500 pcs  │ 100 pcs  │
├──────────┼──────────┼──────────┤
│ 304 SS   │ 201 SS   │ 316 SS   │
├──────────┼──────────┼──────────┤
│ 500ml    │ 450ml    │ 500ml    │
└──────────┴──────────┴──────────┘
```

On mobile: horizontal scroll with sticky first column (spec names). Max 3 options in compare view.

### Desktop Enhancement

On desktop (>768px):
- 2-3 cards per row in a grid layout
- Compare panel as a side drawer instead of full-screen overlay
- Product images larger with zoom on hover

### Interaction Tracking

| Interaction | What to Track | Why |
|-------------|--------------|-----|
| Page view | Quotation opened, device type, timestamp | Delivery confirmation |
| Card view | Which options viewed (scroll depth) | Interest signal per option |
| Compare action | Which options compared | Decision-making pattern |
| "Interested" click | Option selected, timestamp | Strong intent signal |
| "Request Sample" click | Option + sample request | Pre-order signal |
| PDF download | Download timestamp | Offline sharing signal |
| Time on page | Total engagement time | Engagement quality |

### URL Structure

```
https://sourcy.ai/q/{quotation_id_encoded}
```

Example: `https://sourcy.ai/q/20260409-4036-ID-0001`

- URL-safe encoding of quotation ID (slashes → hyphens, # removed)
- Expiry: matches quotation validity (15 days from issue)
- After expiry: show "This quotation has expired. Contact us for an updated quote."

### Data Contract

The interactive interface reads only the customer-facing subset of the quotation JSON:

```json
{
  "quotation_id": "#20260409/4036/ID/0001",
  "date": "2026-04-09",
  "valid_till": "2026-04-24",
  "customer": { "name": "...", "country": "..." },
  "skus": [{
    "sku_number": 1,
    "description": "Custom drink cup",
    "options": [{
      "option_label": "Supplier A",
      "image_url": "https://...",
      "specs": { "material": "304 SS", "capacity": "500ml" },
      "fob_price_usd": 1.96,
      "price_confirmed": true,
      "moq": 200,
      "moq_unit": "pcs",
      "remarks": "Super factory. 48h shipping."
    }]
  }]
}
```

**Excluded from interface data:** `supplier_id`, `supplier_name`, `product_id`, `product_url`, `platform`, `supplier_price_usd`, `selection_reason`, all metadata.

---

## Format 2: PDF (Existing — No Changes)

Fully specified in the current system. See SKILL.md Section 11 for structure.

**Key specs:**
- Page 1: Quotation content (header, metadata, per-SKU options table)
- Page 2: Terms & Conditions (9 clauses)
- Generated via `scripts/generate_quotation_pdf.py`
- Brand constants from `assets/sourcy-brand.md`

---

## Format 3: Text/Table (Existing — Minor Updates)

For WhatsApp/chat delivery. Keep current format. Ensure compatibility with WhatsApp markdown rendering (no complex tables — use simple pipe-delimited format).

---

## Open Questions

1. **Authentication** — Is the interactive quotation link public (anyone with link can view) or behind customer login? Public is simpler but risk of forwarding. Recommendation: public with quotation ID as bearer token (hard to guess UUID-based URL).

2. **Hosting** — Where does the interactive page live? Options: (a) sourcy.ai subdomain, (b) separate micro-frontend, (c) embedded in existing customer portal. Needs engineering input.

3. **Real-time updates** — If a re-quotation is generated for the same SR, does the same URL update or is a new URL sent? Recommendation: new URL per quotation version (old URL shows "superseded" message linking to new version).

4. **Action button backend** — What happens when a customer clicks "Interested" or "Request Sample"? Needs to trigger a workflow (notify GL, create task in S-Cube). This is out of Quotation Bot scope but affects interface design.

5. **Offline/print** — Should the interactive page have a print-friendly CSS? Or is the PDF download sufficient for offline needs?
