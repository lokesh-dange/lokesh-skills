# Sourcy Brand Constants

Brand values for PDF quotation generation. These are the canonical values — do not modify without brand team approval.

---

## Company Information

| Field | Value |
|-------|-------|
| Company Name | Sourcy Global Private Limited |
| Website | sourcy.ai |
| Email | info@sourcyglobal.com |
| Address Line 1 | 68 Circular Road #02-01 |
| Address Line 2 | Singapore 049422 |

## PDF Header Layout

The header appears at the top of every quotation page:

```
[Left-aligned]                                    [Right-aligned]
sourcy.ai | info@sourcyglobal.com
Sourcy Global Private Limited
68 Circular Road #02-01 Singapore 049422           Initial Quotation
```

## Quotation Metadata Block

Immediately below the header:

```
QUOTATION ID                    DATE              VALID TILL
#YYYYMMDD/SR_ID/CC/SEQ          DD Mon YYYY       DD Mon YYYY
Terms: Payment Upon Order
```

## Customer Block

```
QUOTATION FOR                   DELIVERY ADDRESS
[COMPANY NAME]                  [City]
                                [Country]
```

## Colors

| Element | Hex | Usage |
|---------|-----|-------|
| Primary (header bar) | #1A1A2E | Top header background |
| Accent | #E94560 | Brand accent, "Initial Quotation" label |
| Text Primary | #1A1A2E | Body text, table content |
| Text Secondary | #6B7280 | Labels, footnotes, disclaimers |
| Table Header BG | #F3F4F6 | Column header row background |
| Table Border | #D1D5DB | Table grid lines |
| White | #FFFFFF | Page background, table cell background |

## Typography

| Element | Font | Size | Weight |
|---------|------|------|--------|
| Header (company name) | Helvetica | 10pt | Bold |
| Header (url + email) | Helvetica | 8pt | Regular |
| "Initial Quotation" label | Helvetica | 14pt | Bold |
| Quotation ID / Date labels | Helvetica | 7pt | Bold |
| Quotation ID / Date values | Helvetica | 9pt | Regular |
| Customer company name | Helvetica | 11pt | Bold |
| SKU header | Helvetica | 10pt | Bold |
| Table column headers | Helvetica | 7pt | Bold |
| Table body text | Helvetica | 8pt | Regular |
| Footnotes / disclaimers | Helvetica | 7pt | Italic |
| T&C section headers | Helvetica | 9pt | Bold |
| T&C body text | Helvetica | 8pt | Regular |

## Page Layout

| Property | Value |
|----------|-------|
| Page size | A4 (210 × 297 mm) |
| Margins (top) | 20mm |
| Margins (bottom) | 20mm |
| Margins (left) | 15mm |
| Margins (right) | 15mm |
| Page numbering | "-- {n} of {total} --" centered at bottom |

## Standard Text

### Quotation Terms Line
```
Terms: Payment Upon Order
```

### Estimated Pricing Footnote
```
* Estimated pricing. Final pricing confirmed upon supplier response.
```

### Shipping Disclaimer
```
Shipping cost is not included in this initial quotation and will be calculated based on destination, shipping mode, and consolidation at order confirmation.
```

### AI Disclaimer
```
This is an AI-generated quotation. Actual pricing, specifications, and lead times may vary and will be confirmed by our team upon order.
```

### T&C Page Header
```
Sales Terms & Conditions
```

## Quotation Validity

Default validity period: **15 days** from issue date.

Calculated as: `valid_till = issue_date + 15 calendar days`.

## File Naming Convention

```
QT-{YYYY}-{MMDD}-{SEQ}_{SR_DESCRIPTION_SNAKE_CASE}.pdf
```

Example: `QT-2026-0316-001_Aromatherapy_Pouch.pdf`

- `YYYY` — 4-digit year
- `MMDD` — month and day
- `SEQ` — 3-digit zero-padded sequence (001, 002, ...)
- `SR_DESCRIPTION` — short description from SR, snake_cased, max 30 chars
