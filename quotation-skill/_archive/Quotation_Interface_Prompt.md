# Quotation Interface — Design Prompt

Design a mobile-first quotation interface for a B2B sourcing platform (Sourcy). This is a shareable link sent to customers via WhatsApp/chat — they tap the link and see their product quotation in-browser. No login required.

**Context:**
- 90% of users open this on mobile (WhatsApp → browser)
- Customers are procurement buyers evaluating 3-10 supplier options for products they requested
- They need to quickly compare options, understand pricing, and signal interest
- This page is part of an existing activation journey — it MUST match the Sourcy landing page design language exactly (details below)

---

## Design System (match exactly)

**Color Palette:**

| Token | Hex | Usage in this interface |
|-------|-----|------------------------|
| `--color-primary` | `#E8704A` | "I'm Interested" button fill, active/selected states, accent borders on featured cards, compare floating button |
| `--color-primary-light` | `#FFF0EB` | Hover states on primary buttons, selected card background tint, "Add to compare" checked state bg |
| `--color-dark` | `#1C1C1C` | Headlines (SKU titles, price text), sticky header background text, "Request Sample" filled button |
| `--color-success` | `#22B357` | "Best value" badge, checkmarks in comparison table, availability indicators |
| `--color-bg` | `#FFFFFF` | Page background, card backgrounds |
| `--color-bg-muted` | `#F7F7F8` | SKU section backgrounds (alternating), compare table header row, collapsed section bg |
| `--color-border` | `#E5E5E5` | Card borders, table dividers, section separators |
| `--color-text` | `#1C1C1C` | Primary text |
| `--color-text-secondary` | `#6B6B6B` | Remarks, disclaimers, MOQ text, validity date, spec labels in compare table |
| `--color-tag-bg` | `#F0F0F0` with `#666` text | Specification pills/tags ("304 Stainless Steel", "500ml", "Double Wall") |
| `--color-tag-verified` | `#22B357` border + text, transparent bg | Certification or quality tags if present |

**Typography:**
- Font family: `'Inter', 'DM Sans', sans-serif` — clean geometric sans-serif matching the Sourcy landing page
- Sticky header quotation number: 14px medium, `--color-text-secondary`
- SKU section title: 20-24px semibold, `--color-dark`
- Card price (most prominent text): 22-24px bold, `--color-dark`
- Card supplier label ("Option A"): 14px medium, `--color-text-secondary`
- Spec tags: 12px medium
- Remarks: 14px regular, `--color-text-secondary`
- Button text: 14-15px medium
- Disclaimers/footer: 13px regular, `--color-text-secondary`

**Component Patterns (from Sourcy landing page):**
- **Cards:** Border radius 14px, subtle shadow (`0 2px 8px rgba(0,0,0,0.06)`) OR thin `1px solid #E5E5E5` border, 24px padding. Featured/recommended cards get a left-side coral accent border (3px `#E8704A`)
- **Buttons — Primary:** Pill-shaped (`border-radius: 999px`), `#E8704A` fill, white text. Should feel low-commitment and warm, not aggressive
- **Buttons — Secondary:** Pill-shaped, `#1C1C1C` border + text on white, OR `#1C1C1C` fill with white text (use outline variant for "Request Sample" to create clear visual hierarchy below the primary)
- **Badges:** Success badges use `#22B357` bg with white text, rounded-full. Neutral badges use `#F0F0F0` bg with `#666` text, rounded-md
- **Spec pills/tags:** `#F0F0F0` background, `#666` text, 6px border-radius, horizontal wrap
- **Checkmarks:** Green circle checkmarks (`#22B357`) for feature lists — same pattern as the supplier match card on the landing page
- **Whitespace:** Generous — sections breathe. 24-32px spacing between cards, 48px between SKU sections
- **Gradients:** Subtle coral-to-white gradient (`#FFF0EB` → `#FFFFFF`) allowed for hero/header areas — adds warmth without being loud

---

## Page Structure

1. **Sticky header** — Sourcy logo (left), quotation number + validity date right-aligned ("Valid till 24 Apr 2026"), customer company name below. White background, thin bottom border `#E5E5E5`. Keep compact on mobile (~56px height).

2. **SKU section(s)** — Each product the customer requested gets its own section with a header like "SKU 1: Custom Drink Cup (10,000 units)". Section header uses 20-24px semibold in `--color-dark`.

3. **Product option cards** — Each supplier option is a card within the SKU section. Card contains:
   - Product image (prominent — buyers are visual). Full card width on mobile, 16:10 aspect ratio, rounded top corners matching card radius
   - Supplier label (anonymous: "Option A", "Option B" — we don't reveal actual supplier names). Use `--color-text-secondary`, 14px medium
   - FOB price per unit in USD (e.g., "$1.96/unit") — **most visually prominent text** after the image. 22-24px bold, `--color-dark`
   - Minimum order quantity (e.g., "MOQ: 200 pcs") — next to price, 14px regular, `--color-text-secondary`
   - 3-5 key specifications as pills/tags (e.g., "304 Stainless Steel", "500ml", "Double Wall") — `#F0F0F0` bg, `#666` text, 6px radius, horizontal wrapping row
   - Brief remarks line (e.g., "Fast shipping. Logo printing included.") — 14px regular, `--color-text-secondary`, italic optional
   - Two action buttons side by side: "I'm Interested" (primary — pill, `#E8704A` fill, white text) and "Request Sample" (secondary — pill, `#1C1C1C` outline, dark text). "I'm Interested" should feel like a low-commitment signal, not "Buy Now"
   - Checkbox: "Add to compare" — small, bottom of card, `--color-text-secondary` label. When checked, card gets a subtle `#FFF0EB` background tint and a `#E8704A` left accent border (matches the supplier match card pattern from the landing page)
   - If one option is recommended, show a "Best value" badge (`#22B357` bg, white text, rounded-full) pinned to the card's top-right, matching the "Best supplier match" badge style from the landing page

4. **Compare mode** — When 2-3 options are checked, a floating pill button appears at bottom center ("Compare 2 options" — `#E8704A` fill, white text, subtle shadow for elevation). Tapping opens a bottom drawer (mobile) or side panel (desktop) with a comparison table: rows = specs (price, MOQ, material, capacity, etc.), columns = selected options. On mobile this should be a horizontally scrollable table with sticky first column. Table uses `--color-bg-muted` for header row, `--color-border` for cell dividers. Winning values per row highlighted in `#22B357` text.

5. **Footer section:**
   - Shipping disclaimer: "Shipping cost not included and will be calculated at order confirmation" — `--color-text-secondary`, 13px
   - AI disclaimer: "This is an AI-generated quotation. Final pricing confirmed by our team upon order." — `--color-text-secondary`, 13px
   - "Download PDF" button — secondary style (outline pill, `#1C1C1C`)
   - Expandable "Terms & Conditions" accordion — chevron icon, `--color-border` top border

---

## Key UX Requirements

- Cards should be vertically scrollable on mobile, single column
- On desktop (>768px), show 2-3 cards per row in a grid
- Images should be large enough to see product details (not tiny thumbnails)
- Price should be the most visually prominent text element after the image
- "I'm Interested" button should feel like a low-commitment action (warm coral, not aggressive red/green "Buy Now")
- The whole page should load fast — customers are clicking from WhatsApp on spotty mobile connections. No heavy frameworks, minimal JS, optimized images
- Page expires after validity date — show a clean centered message: "This quotation has expired. Contact us for an updated quote." with a muted coral illustration or icon, matching the warm tone of the brand

## Multi-SKU Handling

- If the quotation has multiple SKUs, each SKU is a collapsible section
- First SKU expanded by default, others collapsed with a count badge ("3 options")
- Collapse/expand uses a chevron + smooth animation
- Each SKU section is independent (own options, own compare mode)
- Collapsed sections use `--color-bg-muted` background to visually distinguish

## What I Need

- Mobile view (375px) as the primary design
- Desktop view (1280px) as secondary
- Card component in detail (all states: default, selected for compare, with "Best value" badge)
- Compare mode drawer/overlay
- Expired state
- All using the exact Sourcy design tokens above — no color or typography deviations
