# Input / Output Schema

Full JSON schemas for quotation generation. All fields marked `(required)` must be present; fields marked `(optional)` may be omitted.

---

## Input Schema

### Top-Level Input Object

```json
{
  "source": "supplier_bot | sourcing_bot",
  "quotation_type": "initial | revision",
  "previous_quotation_id": null,
  "revision_reason": null,
  "sourcing_request": { ... },
  "customer": { ... },
  "skus": [ ... ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | Yes | `"supplier_bot"` (customized / re-quotation) or `"sourcing_bot"` (non-customized) |
| `quotation_type` | string | No | `"initial"` (default) or `"revision"`. Determines output formatting (header label, disclaimers, sequence numbering). |
| `previous_quotation_id` | string | Path C | Previous quotation ID (format: `#YYYYMMDD/SR_ID/CC/SEQUENCE`). Required when `quotation_type === "revision"`. |
| `revision_reason` | string | Path C | Why the re-quotation exists: `"price_negotiation"`, `"updated_supplier_data"`, or `"scope_change"`. Required when `quotation_type === "revision"`. |
| `sourcing_request` | object | Yes | The SR from S-Cube |
| `customer` | object | Yes | Customer details from S-Cube |
| `skus` | array | Yes | One or more SKUs, each with supplier options |

### sourcing_request

```json
{
  "sr_id": "3951",
  "product_category": "Home Fragrance",
  "description": "Botanical wax sachets for aromatherapy, custom logo and fragrance",
  "quantity": 500,
  "quantity_unit": "pcs",
  "target_price_usd": 2.50,
  "customization_required": true,
  "customization_details": "Custom logo, custom fragrance blends, branded packaging",
  "maturity": "medium",
  "created_date": "2026-03-14",
  "notes": "Customer wants eco-friendly materials, ISO certification preferred"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `sr_id` | string | Yes | S-Cube sourcing request ID |
| `product_category` | string | Yes | Product category for this SR |
| `description` | string | Yes | Human-readable SR description |
| `quantity` | number | Yes | Customer's desired order quantity |
| `quantity_unit` | string | Yes | Unit of quantity (pcs, kg, sets, etc.) |
| `target_price_usd` | number | No | Customer's target unit price in USD (confidential — do NOT reveal) |
| `customization_required` | boolean | Yes | Whether customization is needed |
| `customization_details` | string | No | What customization the customer wants |
| `maturity` | string | No | SR maturity level: `"low"`, `"medium"`, `"high"` |
| `created_date` | string | No | ISO date when SR was created |
| `notes` | string | No | Additional context from activation bot |

### customer

```json
{
  "company_name": "THE GOODS DEPT.",
  "contact_name": "Sarah Chen",
  "contact_email": "sarah@thegoodsdept.com",
  "delivery_address": {
    "city": "Jakarta",
    "country": "Indonesia",
    "country_code": "ID",
    "full_address": "Jl. Sudirman No. 52, Jakarta 10220, Indonesia"
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `company_name` | string | Yes | Customer's company name |
| `contact_name` | string | No | Primary contact person |
| `contact_email` | string | No | Contact email |
| `delivery_address.city` | string | Yes | Delivery city |
| `delivery_address.country` | string | Yes | Delivery country name |
| `delivery_address.country_code` | string | Yes | ISO 2-letter country code |
| `delivery_address.full_address` | string | No | Full street address |

### skus (array of SKU objects)

```json
{
  "sku_number": 1,
  "description": "Botanical Wax Sachets — Aromatherapy",
  "customer_requirements": "Eco-friendly wax, 5-7cm size range, ISO certified preferred",
  "supplier_options": [ ... ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `sku_number` | number | Yes | Sequential SKU identifier within this SR |
| `description` | string | Yes | Customer's product description for this SKU |
| `customer_requirements` | string | No | Specific requirements for this SKU |
| `supplier_options` | array | Yes | One or more supplier options (see below) |

### supplier_options (array of option objects)

```json
{
  "supplier_id": "SUP-12345",
  "supplier_name": "Guangzhou Wax Factory Co., Ltd.",
  "product_id": "PRD-67890",
  "product_url": "https://detail.1688.com/offer/678901234.html",
  "platform": "1688",
  "image_url": "https://cbu01.alicdn.com/img/example.jpg",
  "specs": {
    "material": "Pure soy wax",
    "size": "5.5 x 7.8 x 1 cm",
    "weight": "45g",
    "certifications": ["ISO", "GMP"],
    "other": {}
  },
  "unit_price": 12.80,
  "price_currency": "CNY",
  "unit_price_usd": 1.78,
  "price_confirmed": true,
  "price_range_usd": null,
  "moq": 200,
  "moq_unit": "pcs",
  "lead_time_days": 25,
  "lead_time_confirmed": true,
  "customization_capabilities": {
    "logo": true,
    "custom_fragrance": true,
    "custom_size": true,
    "custom_color": true,
    "custom_mold": false,
    "notes": "Logo included in unit price. Custom fragrance blends available."
  },
  "remarks": "Certified manufacturer, beeswax option also available.",
  "response_status": "responded",
  "confidence": "confirmed",
  "original_quoted_fob_usd": null,
  "is_alternative_product": false,
  "negotiation_context": null
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `supplier_id` | string | Yes | Internal supplier identifier |
| `supplier_name` | string | Yes | Actual supplier company name (internal only) |
| `product_id` | string | Yes | Internal product identifier |
| `product_url` | string | Yes | Source listing URL (1688/Alibaba) |
| `platform` | string | Yes | Source platform: `"1688"` or `"alibaba"`. Determines messaging channel and URL context. Internal only — not shown in customer output. |
| `image_url` | string | No | Product image URL |
| `specs` | object | Yes | Key specifications (at minimum one field) |
| `specs.material` | string | No | Primary material |
| `specs.size` | string | No | Dimensions |
| `specs.weight` | string | No | Product weight |
| `specs.certifications` | array | No | List of certifications |
| `specs.other` | object | No | Category-specific specs |
| `unit_price` | number | Yes* | Supplier's quoted price in original currency |
| `price_currency` | string | Yes* | Currency code (CNY, USD, etc.) |
| `unit_price_usd` | number | No | Pre-converted USD price (if available) |
| `price_confirmed` | boolean | Yes | `true` if supplier confirmed; `false` if estimated |
| `price_range_usd` | object | No | `{"min": 1.50, "max": 2.20}` for estimated pricing |
| `moq` | number | Yes | Minimum order quantity |
| `moq_unit` | string | Yes | Unit for MOQ (pcs, sets, kg, etc.) |
| `lead_time_days` | number | No | Production lead time in days |
| `lead_time_confirmed` | boolean | No | Whether lead time is confirmed or estimated |
| `customization_capabilities` | object | No | What customization this supplier can do (Path B only) |
| `remarks` | string | No | Additional supplier notes, catch-all |
| `response_status` | string | No | `"responded"`, `"non_responsive"`, `"partial"` |
| `confidence` | string | No | `"confirmed"` or `"estimated"` |
| `original_quoted_fob_usd` | number | No | FOB price from the previous quotation. Present only for revisions (Path C). Internal only. |
| `is_alternative_product` | boolean | No | `true` if this option is a cheaper alternative found during negotiation (not the original product). Defaults to `false`. |
| `negotiation_context` | string | No | Human-readable explanation of what changed (e.g., "Price reduced by removing custom fragrance"). Present only for revisions. Internal only. |

*At least one of `unit_price` + `price_currency` OR `unit_price_usd` OR `price_range_usd` must be present.

---

## Output Schemas

### Quotation Metadata JSON (Full Internal Output)

This is the complete output including all internal fields. Consumed by Brain, Concierge Bot, and internal systems.

```json
{
  "quotation_id": "#20260316/3951/ID/0001",
  "quotation_file_id": "QT-2026-0316-001",
  "quotation_type": "initial",
  "previous_quotation_id": null,
  "revision_reason": null,
  "date": "2026-03-16",
  "valid_till": "2026-04-15",
  "terms": "Payment Upon Order",
  "sr_id": "3951",
  "source": "supplier_bot",
  "customer": {
    "company_name": "THE GOODS DEPT.",
    "contact_name": "Sarah Chen",
    "delivery_city": "Jakarta",
    "delivery_country": "Indonesia",
    "delivery_country_code": "ID"
  },
  "skus": [
    {
      "sku_number": 1,
      "description": "Botanical Wax Sachets — Aromatherapy",
      "options_count": 3,
      "options": [
        {
          "option_label": "Supplier A",
          "supplier_id": "SUP-12345",
          "supplier_name": "Guangzhou Wax Factory Co., Ltd.",
          "product_id": "PRD-67890",
          "product_url": "https://detail.1688.com/offer/678901234.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/example.jpg",
          "specs": {
            "material": "Pure soy wax",
            "size": "5.5 x 7.8 x 1 cm",
            "certifications": ["ISO", "GMP"]
          },
          "supplier_price_usd": 1.98,
          "fob_price_usd": 2.18,
          "price_confirmed": true,
          "moq": 200,
          "moq_unit": "pcs",
          "lead_time_days": 25,
          "remarks": "Lead time: 25 days. Logo included in price. Custom fragrance, size, color available. Beeswax option. Certified manufacturer.",
          "rank": 1,
          "selection_rationale": "Best certification coverage (ISO+GMP), lowest MOQ, competitive pricing.",
          "original_quoted_fob_usd": null,
          "is_alternative_product": false,
          "negotiation_context": null
        },
        {
          "option_label": "Supplier B",
          "supplier_id": "SUP-23456",
          "supplier_name": "Shenzhen Candle Art Co., Ltd.",
          "product_id": "PRD-78901",
          "product_url": "https://detail.1688.com/offer/789012345.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/example2.jpg",
          "specs": {
            "material": "Soy + beeswax blend",
            "size": "6.0 x 8.0 x 1.2 cm",
            "certifications": ["ISO 9001"]
          },
          "supplier_price_usd": 2.20,
          "fob_price_usd": 2.42,
          "price_confirmed": true,
          "moq": 300,
          "moq_unit": "pcs",
          "lead_time_days": 20,
          "remarks": "Lead time: 20 days. Logo +$0.10 at MOQ 300. Custom mold at MOQ 1,000. Dried flower embed options.",
          "rank": 2,
          "selection_rationale": "Fastest lead time, unique dried flower options, beeswax blend differentiator.",
          "original_quoted_fob_usd": null,
          "is_alternative_product": false,
          "negotiation_context": null
        },
        {
          "option_label": "Supplier C",
          "supplier_id": "SUP-34567",
          "supplier_name": "Yiwu Nature Scent Trading Co.",
          "product_id": "PRD-89012",
          "product_url": "https://detail.1688.com/offer/890123456.html",
          "platform": "1688",
          "image_url": null,
          "specs": {
            "material": "Coconut wax",
            "size": "5.0 x 7.5 x 0.8 cm",
            "certifications": []
          },
          "supplier_price_usd": null,
          "fob_price_usd": null,
          "fob_price_range_usd": { "min": 1.65, "max": 2.42 },
          "price_confirmed": false,
          "moq": 500,
          "moq_unit": "pcs",
          "lead_time_days": 20,
          "remarks": "Lead time: ~20 days. Estimated pricing — confirmed upon supplier response. Custom packaging available.",
          "rank": 3,
          "selection_rationale": "Coconut wax alternative for eco-conscious positioning. Estimated pricing pending supplier confirmation.",
          "original_quoted_fob_usd": null,
          "is_alternative_product": false,
          "negotiation_context": null
        }
      ]
    },
    {
      "sku_number": 2,
      "description": "Gradient Sachet Packaging Bags",
      "options_count": 2,
      "options": [
        {
          "option_label": "Supplier A",
          "supplier_id": "SUP-45678",
          "supplier_name": "Dongguan Flexible Pack Co.",
          "product_id": "PRD-90123",
          "product_url": "https://detail.1688.com/offer/901234567.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/example3.jpg",
          "specs": {
            "material": "Aluminum foil / mylar",
            "size": "10 x 15 cm",
            "certifications": ["Food-grade"]
          },
          "supplier_price_usd": 0.04,
          "fob_price_usd": 0.04,
          "price_confirmed": true,
          "moq": 1000,
          "moq_unit": "pcs",
          "lead_time_days": 7,
          "remarks": "Lead time: 7 days. Custom print at MOQ 2,000 (+$0.01/pc). Multiple gradient colors. Custom sizes.",
          "rank": 1,
          "selection_rationale": "Confirmed pricing, fast lead time, custom print capability.",
          "original_quoted_fob_usd": null,
          "is_alternative_product": false,
          "negotiation_context": null
        },
        {
          "option_label": "Supplier B",
          "supplier_id": "SUP-56789",
          "supplier_name": "Wenzhou Star Packaging Ltd.",
          "product_id": "PRD-01234",
          "product_url": "https://detail.1688.com/offer/012345678.html",
          "platform": "alibaba",
          "image_url": null,
          "specs": {
            "material": "Aluminum foil / PE",
            "size": "10 x 15 cm",
            "certifications": ["Food-grade", "SGS"]
          },
          "supplier_price_usd": null,
          "fob_price_usd": null,
          "fob_price_range_usd": { "min": 0.03, "max": 0.06 },
          "price_confirmed": false,
          "moq": 2000,
          "moq_unit": "pcs",
          "lead_time_days": 10,
          "remarks": "Lead time: ~10 days. Estimated pricing. Custom printing and sizes available.",
          "rank": 2,
          "selection_rationale": "SGS certified, estimated pricing pending. Potential cost advantage at volume.",
          "original_quoted_fob_usd": null,
          "is_alternative_product": false,
          "negotiation_context": null
        }
      ]
    }
  ],
  "has_estimated_pricing": true,
  "estimated_pricing_footnote": "* Estimated pricing. Final pricing confirmed upon supplier response.",
  "shipping_disclaimer": "Shipping cost is not included in this quotation and will be calculated based on destination, shipping mode, and consolidation at order confirmation.",
  "ai_disclaimer": "This is an AI-generated quotation. Actual pricing, specifications, and lead times may vary and will be confirmed by our team upon order.",
  "pdf_filename": "QT-2026-0316-001_Aromatherapy_Pouch.pdf",
  "generated_at": "2026-03-16T14:30:00Z"
}
```

### PDF Generation Input

The `generate_quotation_pdf.py` script accepts the same metadata JSON as input. It reads all fields and renders only the customer-facing subset.

### Text Table Output

Returned as a formatted string (not saved to file). Format shown in SKILL.md.

---

## Example Payloads

### Path A: Non-Customized Input (Sourcing Bot)

```json
{
  "source": "sourcing_bot",
  "quotation_type": "initial",
  "sourcing_request": {
    "sr_id": "4102",
    "product_category": "Packaging",
    "description": "Standard kraft paper bags, no customization",
    "quantity": 5000,
    "quantity_unit": "pcs",
    "customization_required": false,
    "maturity": "high"
  },
  "customer": {
    "company_name": "Green Living Store",
    "delivery_address": {
      "city": "Singapore",
      "country": "Singapore",
      "country_code": "SG"
    }
  },
  "skus": [
    {
      "sku_number": 1,
      "description": "Kraft Paper Bags — Medium (25x30cm)",
      "supplier_options": [
        {
          "supplier_id": "SUP-99001",
          "supplier_name": "Hangzhou Paper Products Co.",
          "product_id": "PRD-55001",
          "product_url": "https://detail.1688.com/offer/555001.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/kraft1.jpg",
          "specs": { "material": "120gsm kraft", "size": "25 x 30 cm" },
          "unit_price_usd": 0.08,
          "price_confirmed": true,
          "moq": 2000,
          "moq_unit": "pcs",
          "lead_time_days": 5,
          "remarks": "Stock item, fast shipping.",
          "response_status": "responded",
          "confidence": "confirmed"
        }
      ]
    }
  ]
}
```

In Path A, supplier options come with `price_confirmed: true` and no `customization_capabilities` field. The Sourcing Bot sourced these from catalog listings.

### Path B: Customized Input (Supplier Bot)

```json
{
  "source": "supplier_bot",
  "quotation_type": "initial",
  "sourcing_request": {
    "sr_id": "3951",
    "product_category": "Home Fragrance",
    "description": "Botanical wax sachets for aromatherapy, custom logo and fragrance",
    "quantity": 500,
    "quantity_unit": "pcs",
    "target_price_usd": 2.50,
    "customization_required": true,
    "customization_details": "Custom logo, custom fragrance blends, branded packaging",
    "maturity": "medium"
  },
  "customer": {
    "company_name": "THE GOODS DEPT.",
    "delivery_address": {
      "city": "Jakarta",
      "country": "Indonesia",
      "country_code": "ID"
    }
  },
  "skus": [
    {
      "sku_number": 1,
      "description": "Botanical Wax Sachets — Aromatherapy",
      "customer_requirements": "Eco-friendly wax, 5-7cm size range, ISO certified preferred",
      "supplier_options": [
        {
          "supplier_id": "SUP-12345",
          "supplier_name": "Guangzhou Wax Factory Co., Ltd.",
          "product_id": "PRD-67890",
          "product_url": "https://detail.1688.com/offer/678901234.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/example.jpg",
          "specs": {
            "material": "Pure soy wax",
            "size": "5.5 x 7.8 x 1 cm",
            "certifications": ["ISO", "GMP"]
          },
          "unit_price": 12.80,
          "price_currency": "CNY",
          "unit_price_usd": 1.98,
          "price_confirmed": true,
          "moq": 200,
          "moq_unit": "pcs",
          "lead_time_days": 25,
          "lead_time_confirmed": true,
          "customization_capabilities": {
            "logo": true,
            "custom_fragrance": true,
            "custom_size": true,
            "custom_color": true,
            "custom_mold": false,
            "notes": "Logo included in unit price. Custom fragrance blends available."
          },
          "remarks": "Certified manufacturer, beeswax option also available.",
          "response_status": "responded",
          "confidence": "confirmed"
        },
        {
          "supplier_id": "SUP-34567",
          "supplier_name": "Yiwu Nature Scent Trading Co.",
          "product_id": "PRD-89012",
          "product_url": "https://detail.1688.com/offer/890123456.html",
          "platform": "1688",
          "image_url": null,
          "specs": {
            "material": "Coconut wax",
            "size": "5.0 x 7.5 x 0.8 cm"
          },
          "unit_price_usd": null,
          "price_confirmed": false,
          "price_range_usd": { "min": 1.50, "max": 2.20 },
          "moq": 500,
          "moq_unit": "pcs",
          "lead_time_days": 20,
          "lead_time_confirmed": false,
          "customization_capabilities": {
            "logo": true,
            "custom_fragrance": false,
            "custom_size": true,
            "notes": "Custom packaging available."
          },
          "remarks": "Estimated pricing, pending supplier confirmation.",
          "response_status": "partial",
          "confidence": "estimated"
        }
      ]
    }
  ]
}
```

In Path B, supplier options include `customization_capabilities`, may have `price_confirmed: false` with `price_range_usd` for estimated pricing, and may have partial response status from non-responsive suppliers.

### Path C: Re-Quotation Input (from Brain, after price negotiation)

```json
{
  "source": "supplier_bot",
  "quotation_type": "revision",
  "previous_quotation_id": "#20260316/3951/ID/0001",
  "revision_reason": "price_negotiation",
  "sourcing_request": {
    "sr_id": "3951",
    "product_category": "Home Fragrance",
    "description": "Botanical wax sachets for aromatherapy, custom logo (fragrance negotiable)",
    "quantity": 500,
    "quantity_unit": "pcs",
    "customization_required": true,
    "customization_details": "Custom logo (fragrance dropped for cost reduction)",
    "maturity": "medium"
  },
  "customer": {
    "company_name": "THE GOODS DEPT.",
    "delivery_address": {
      "city": "Jakarta",
      "country": "Indonesia",
      "country_code": "ID"
    }
  },
  "skus": [
    {
      "sku_number": 1,
      "description": "Botanical Wax Sachets — Aromatherapy",
      "customer_requirements": "Eco-friendly wax, 5-7cm size range, target price ~$1.80/unit",
      "supplier_options": [
        {
          "supplier_id": "SUP-12345",
          "supplier_name": "Guangzhou Wax Factory Co., Ltd.",
          "product_id": "PRD-67890",
          "product_url": "https://detail.1688.com/offer/678901234.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/example.jpg",
          "specs": {
            "material": "Pure soy wax",
            "size": "5.5 x 7.8 x 1 cm",
            "certifications": ["ISO", "GMP"]
          },
          "unit_price": 11.88,
          "price_currency": "CNY",
          "unit_price_usd": 1.65,
          "price_confirmed": true,
          "moq": 200,
          "moq_unit": "pcs",
          "lead_time_days": 20,
          "lead_time_confirmed": true,
          "customization_capabilities": {
            "logo": true,
            "custom_fragrance": false,
            "custom_size": true,
            "custom_color": true,
            "custom_mold": false,
            "notes": "Standard lavender fragrance only. Custom fragrance removed for lower price."
          },
          "remarks": "Standard lavender fragrance (custom removed for lower price). Logo still included.",
          "response_status": "responded",
          "confidence": "confirmed",
          "original_quoted_fob_usd": 2.18,
          "is_alternative_product": false,
          "negotiation_context": "Price reduced from $1.98 to $1.65 by removing custom fragrance. Standard lavender only."
        },
        {
          "supplier_id": "SUP-12345",
          "supplier_name": "Guangzhou Wax Factory Co., Ltd.",
          "product_id": "PRD-67891",
          "product_url": "https://detail.1688.com/offer/678901235.html",
          "platform": "1688",
          "image_url": null,
          "specs": {
            "material": "Paraffin wax",
            "size": "5.5 x 7.8 x 1 cm"
          },
          "unit_price_usd": 1.40,
          "price_confirmed": true,
          "moq": 300,
          "moq_unit": "pcs",
          "lead_time_days": 15,
          "lead_time_confirmed": true,
          "remarks": "Budget material alternative. Not eco-friendly. Logo available.",
          "response_status": "responded",
          "confidence": "confirmed",
          "original_quoted_fob_usd": null,
          "is_alternative_product": true,
          "negotiation_context": "Cheaper material alternative (paraffin vs soy) offered by same supplier during price negotiation."
        },
        {
          "supplier_id": "SUP-23456",
          "supplier_name": "Shenzhen Candle Art Co., Ltd.",
          "product_id": "PRD-78901",
          "product_url": "https://detail.1688.com/offer/789012345.html",
          "platform": "1688",
          "image_url": "https://cbu01.alicdn.com/img/example2.jpg",
          "specs": {
            "material": "Soy + beeswax blend",
            "size": "6.0 x 8.0 x 1.2 cm",
            "certifications": ["ISO 9001"]
          },
          "unit_price_usd": 2.10,
          "price_confirmed": true,
          "moq": 500,
          "moq_unit": "pcs",
          "lead_time_days": 20,
          "lead_time_confirmed": true,
          "remarks": "Minimum reduction from original $2.20. Firm at $2.10 for MOQ 500.",
          "response_status": "responded",
          "confidence": "confirmed",
          "original_quoted_fob_usd": 2.42,
          "is_alternative_product": false,
          "negotiation_context": "Supplier firm on pricing. Only $0.10 reduction at higher MOQ (500 vs 300)."
        }
      ]
    }
  ]
}
```

In Path C:
- `quotation_type` is `"revision"` and `previous_quotation_id` references the original quotation
- `revision_reason` is `"price_negotiation"` (other values: `"updated_supplier_data"`, `"scope_change"`)
- Supplier options include `original_quoted_fob_usd` showing what the customer previously saw
- `is_alternative_product` flags options that are cheaper alternatives (not the original product)
- `negotiation_context` explains what changed for internal audit (never shown to customer)
- The same supplier may appear multiple times (once for the original product with reduced price, once for an alternative product)
