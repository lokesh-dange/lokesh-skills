# Raw Data Transformation

How to transform the raw Sourcing Logic API response into the clean input format expected by the Quotation Bot skill.

**Classification:** Tool (deterministic mapping, no LLM judgment required)

---

## API Flow

### Step 1: Get Run ID

```
GET https://substantial-early-solstice.mastra.cloud/api/workflows/batchSourcingWorkflow/runs/{SR_ID}
```

**Response structure:**
```json
{
  "runId": "uuid",
  "status": "success",
  "result": [
    {
      "run_id": "100e047b-704a-4562-a32f-0b0671282900",
      "status": "success",
      "item_title": "Custom drink cup"
    }
  ],
  "payload": [ ... ],
  "steps": { ... }
}
```

**Extract:** `result[0].run_id` — this is the UUID for the S3 results file.

### Step 2: Get Sourcing Results

```
GET https://sourcy-data-lake.s3.ap-southeast-1.amazonaws.com/uploads/sourcing-results-full/{run_id}.json
```

**Response structure:** Array of items (one per sourcing request in batch). Each item has:
- `input_data` — SR context, veto/re-rank specs
- `products` — array of ~1,500 raw product objects
- `spec_matching_api_result` — audit trail of spec matching

**Extract:** `[0].products` for the product array, `[0].input_data` for specs and SR context.

---

## Field Mapping: Raw Product → Quotation Supplier Option

### Product Identity

| Raw API Field | Target Field | Transformation |
|---------------|-------------|----------------|
| `item_id` | `product_id` | Use as-is (string) |
| `product_url` | `product_url` | Use as-is. If null, construct: see URL Construction below |
| `title` | `product_title` | Use as-is (English title) |
| `title_origin` | `product_title_origin` | Use as-is (Chinese title, internal only) |
| `img` or `image_url` | `image_url` | Prefer `image_url`; fall back to `img` |
| `platform_id` | `platform` | Map: `"1688_en"`, `"1688_cn"`, `"1688_image"` → `"1688"`; `"alibaba"`, `"alibaba_tmapi"` → `"alibaba"` |

### URL Construction (when `product_url` is null)

```
platform_id = "1688_*"  → "https://detail.1688.com/offer/{item_id}.html"
platform_id = "alibaba*" → "https://www.alibaba.com/product-detail/_{item_id}.html"
```

### Pricing

| Raw API Field | Target Field | Transformation |
|---------------|-------------|----------------|
| `price` | `unit_price` | Parse string to float (e.g., "0.03" → 0.03) |
| `currency` | `price_currency` | Use as-is (typically "CNY") |
| `price_range` | `price_range_raw` | Store as-is for reference |
| — | `unit_price_usd` | **Calculate:** `unit_price / exchange_rate`. Default rate: 7.20 CNY/USD. If `currency` is "USD", use `unit_price` directly. |
| — | `price_confirmed` | **Set to `true`** for non-custom workflow (catalog listed prices are supplier-published base prices) |
| — | `fob_price_usd` | **Calculate:** `unit_price_usd × 1.10` (10% sourcing margin). Round to 2 decimal places. |

**Price parsing edge cases:**
- `price` = "0.03" → 0.03 (valid)
- `price` = "1.50-2.80" → treat as range: `price_range_usd = { min: 1.50/7.20*1.10, max: 2.80/7.20*1.10 }`, set `price_confirmed: false`
- `price` = "" or null → no price data, mark for elimination in shortlisting Stage 1

### Supplier Information

| Raw API Field | Target Field | Transformation |
|---------------|-------------|----------------|
| `supplier_id` | `supplier_id` | Use as-is |
| `supplier_name` | `supplier_name` | Use as-is (internal only — never shown to customer) |
| `supplier_region` | `supplier_region` | Use as-is |
| `shop_info.company_name` | `supplier_company` | Use as-is (internal only) |
| `shop_info.is_super_factory` | `is_super_factory` | Boolean, use as-is |
| `shop_info.is_powerful_seller` | `is_powerful_seller` | Boolean, use as-is |

### MOQ & Delivery

| Raw API Field | Target Field | Transformation |
|---------------|-------------|----------------|
| `moq` | `moq` | Parse to integer. If string like "50", convert to 50. |
| `quantity_begin` | — | Fallback for `moq` if `moq` is null |
| — | `moq_unit` | Default to `"pcs"`. If available from product details, use actual unit. |
| `delivery_info.ship_in_48h` | `fast_shipping` | Boolean flag |
| `delivery_info.area_from` | `supplier_location` | Array of region strings |
| `delivery_info.free_shipping` | `free_shipping` | Boolean flag |
| — | `lead_time_days` | Not available from catalog data. Set to `null`. |
| — | `lead_time_confirmed` | Set to `false` |

### Sales & Quality Signals

| Raw API Field | Target Field | Transformation |
|---------------|-------------|----------------|
| `sale_info.sale_quantity_90days` | `sales_90d` | Use as-is (string like "100K+") |
| `sale_info.sale_quantity_int` | `sales_90d_int` | Integer for sorting/filtering |
| `item_repurchase_rate` | `repurchase_rate` | Parse percentage string to float (e.g., "16%" → 0.16) |
| `low_refund_rate` | `low_refund_rate` | Boolean, use as-is |
| `one_piece_min_order` | `sample_available` | Boolean (one-piece MOQ implies samples possible) |

### AI Matching Data

| Raw API Field | Target Field | Transformation |
|---------------|-------------|----------------|
| `relevance_score` | `relevance_score` | Integer 0-5, use as-is |
| `relevance_reasoning` | `relevance_reasoning` | String, use as-is (internal) |
| `spec_analysis` | `spec_analysis` | Array of spec match objects, use as-is. Each has: `spec_name`, `spec_value` (required), `product_value` (found), `match_status`, `confidence` |

### Spec Extraction (for quotation display)

From `spec_analysis`, extract a flat `specs` object for customer-facing display:

```javascript
specs = {}
for each entry in spec_analysis:
  if entry.product_value !== null:
    specs[entry.spec_name] = entry.product_value
```

Example:
```json
{
  "material": "stainless steel",
  "capacity": "500ml",
  "insulation": "double wall vacuum"
}
```

### Fields Set to Defaults (Non-Custom Workflow)

These fields exist in the Quotation Bot input schema but are not applicable for non-custom SRs:

| Field | Default Value | Reason |
|-------|--------------|--------|
| `customization_capabilities` | `null` | No customization in Workflow 1 |
| `customization_details` | `null` | No customization in Workflow 1 |
| `response_status` | `"catalog"` | Data from catalog, not supplier conversation |
| `negotiation_context` | `null` | No negotiation in initial quotation |
| `is_alternative_product` | `false` | Not a re-quotation |
| `original_quoted_fob_usd` | `null` | Not a revision |

---

## SR and Customer Data

The sourcing API provides product data but **not** customer data. These must come from S-Cube:

| Field | Source | Notes |
|-------|--------|-------|
| `sr_id` | From the API call parameter (the SR ID used in API 1) | |
| `product_category` | `input_data.original_requirement.title` | Or from S-Cube SR record |
| `description` | `input_data.original_requirement.description` | |
| `quantity` | `input_data.original_requirement.target_quantity` | |
| `quantity_unit` | `input_data.original_requirement.target_quantity_unit` | |
| `target_price_usd` | `input_data.original_requirement.target_price` | Confidential — never expose to customer |
| `needs_customization` | `input_data.original_requirement.needs_customization` | Should be `false` for Workflow 1 |
| `customer.company_name` | S-Cube | Not in sourcing API |
| `customer.delivery_address` | S-Cube | Not in sourcing API |
| `customer.contact_name` | S-Cube | Not in sourcing API |

### Veto and Re-Rank Specs (from input_data)

```
input_data.specs.veto_specs → array of veto specs
input_data.specs.re_rank_specs → array of re-rank specs
```

Each veto spec has: `spec_id`, `spec_name`, `mandatory_values`, `spec_type`, `matching_rule`, `veto_score`, `reasoning`

Each re-rank spec has: `spec_id`, `spec_name`, `acceptable_values`, `spec_type`, `matching_rule`, `re_rank_score`, `reasoning`

These are passed through to the shortlisting logic unchanged.

---

## Output Shape

After transformation, each product becomes:

```json
{
  "product_id": "683214567",
  "product_url": "https://detail.1688.com/offer/683214567.html",
  "product_title": "Custom Stainless Steel Tumbler 500ml Double Wall Vacuum Insulated",
  "image_url": "https://cbu01.alicdn.com/img/...",
  "platform": "1688",

  "unit_price": 12.80,
  "price_currency": "CNY",
  "unit_price_usd": 1.78,
  "fob_price_usd": 1.96,
  "price_confirmed": true,

  "supplier_id": "b2b-2201234567",
  "supplier_name": "Yongkang Steel Products Co., Ltd.",
  "supplier_region": "Zhejiang",
  "is_super_factory": true,
  "is_powerful_seller": false,

  "moq": 200,
  "moq_unit": "pcs",
  "lead_time_days": null,
  "fast_shipping": true,
  "free_shipping": false,

  "sales_90d": "50K+",
  "repurchase_rate": 0.16,
  "low_refund_rate": true,
  "sample_available": true,

  "relevance_score": 4,
  "relevance_reasoning": "Strong match: stainless steel tumbler, 500ml capacity, double wall insulation...",
  "spec_analysis": [...],
  "specs": {
    "material": "304 stainless steel",
    "capacity": "500ml",
    "insulation": "double wall vacuum",
    "weight": "280g"
  }
}
```

---

## Implementation Notes

- This transformation runs as a **Tool** (deterministic) before the Quotation Bot skill is invoked
- Exchange rate should be parameterized (default 7.20, can be overridden)
- Log the count of products before/after transformation for debugging
- Products with unparseable prices should be logged and excluded (not errored)
- The `spec_matching_api_result` from the API response is an audit trail — store it in metadata but don't process it in the quotation pipeline
