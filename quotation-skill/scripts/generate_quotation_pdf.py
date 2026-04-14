#!/usr/bin/env python3
"""
Sourcy Quotation PDF Generator (v2)

Generates branded PDF quotations from structured JSON input.
Uses HTML-to-PDF rendering via Playwright for pixel-perfect output
matching the Curated Conduit design system from Stitch.

Usage:
    python generate_quotation_pdf.py --input quotation_data.json --output quotation.pdf

Dependencies:
    pip install jinja2 playwright
    playwright install chromium
"""

import argparse
import asyncio
import base64
import json
import math
import sys
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TEMPLATE_DIR = Path(__file__).parent
TEMPLATE_FILE = "quotation-template.html"

OPTIONS_PER_PAGE1 = 5       # hero page fits ~5 option rows
OPTIONS_PER_CONTINUATION = 8  # continuation page (no hero) fits ~8

DEFAULT_SUPPORT_EMAIL = "info@sourceyglobal.com"
DEFAULT_LEGAL_NAME = "Sourcy Global Private Limited"
DEFAULT_EXCHANGE_RATE = 7.20


def _make_initials_avatar(name: str, size: int = 200) -> str:
    """Generate a base64-encoded SVG avatar with the person's initials.

    Returns a data URI suitable for use in an <img src="..."> tag.
    Uses the Sourcy brand teal (#0D7377) as background.
    """
    initials = "".join(part[0].upper() for part in name.split() if part)[:2]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
        f'<rect width="{size}" height="{size}" rx="{size // 2}" fill="#0D7377"/>'
        f'<text x="50%" y="50%" dominant-baseline="central" text-anchor="middle" '
        f'fill="white" font-family="Arial,Helvetica,sans-serif" '
        f'font-size="{size * 0.42}" font-weight="600">{initials}</text></svg>'
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def _get_account_manager_photo() -> str:
    """Return the account manager photo URL.

    Priority:
    1. Hosted URL (kommodo.ai)
    2. Local file  assets/michael-angaa.png  (base64 data URI)
    3. Generated initials avatar as fallback
    """
    # Hosted photo of Michael Angaa (direct image URL)
    hosted_url = "https://plain-apac-prod-public.komododecks.com/202604/13/UIpO8epFYfcYWgnPFN8K/image.png"
    if hosted_url:
        return hosted_url

    local_photo = Path(__file__).parent.parent / "assets" / "michael-angaa.png"
    if local_photo.exists():
        b64 = base64.b64encode(local_photo.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return _make_initials_avatar("Michael Angaa")


# Hardcoded account manager — always Michael Angaa
DEFAULT_ACCOUNT_MANAGER = {
    "name": "Michael Angaa",
    "title": "Sourcy's Account Manager",
    "photo_url": _get_account_manager_photo(),
}

# 7 standard T&C clauses
TERMS_AND_CONDITIONS = [
    {
        "number": 1,
        "title": "QUOTATION VALIDITY",
        "text": (
            "This quotation is valid for a period of 15 calendar days from the "
            "date of issuance. Due to the volatility of global manufacturing and "
            "material costs, pricing is subject to adjustment thereafter. Expired "
            "quotations must be re-confirmed or reissued prior to proceeding with "
            "any order or payment."
        ),
    },
    {
        "number": 2,
        "title": "PRICING & PAYMENT",
        "text": (
            "A 40% initial deposit is required to initiate raw material procurement. "
            "The remaining 60% balance is payable upon Quality Assurance clearance "
            "and prior to port departure. All prices quoted are based on the "
            "indicated minimum order quantity. Lower quantities may incur higher "
            "unit prices; larger volumes may be eligible for discounted rates, "
            "subject to supplier confirmation. Prices may change if there are "
            "revisions to order quantity, product specifications, or delivery method."
        ),
    },
    {
        "number": 3,
        "title": "PRODUCT REPRESENTATIONS & SAMPLING",
        "text": (
            "All images and product visuals provided are for reference only. Final "
            "products may vary slightly in color, finish, or packaging due to "
            "manufacturing tolerances and material batches. Sampling is highly "
            "recommended before bulk order confirmation. Sample costs will be quoted "
            "separately, typically 1-2 pieces per SKU. Sampling fees include product "
            "cost, local delivery, and international shipping."
        ),
    },
    {
        "number": 4,
        "title": "QUALITY ASSURANCE",
        "text": (
            "Sourcy maintains a strict 2.5 AQL standard for all hardware shipments. "
            "Third-party inspections (SGS/Intertek) may be requested at the buyer's "
            "expense prior to final shipment."
        ),
    },
    {
        "number": 5,
        "title": "LEAD TIMES & LOGISTICS",
        "text": (
            "Quoted lead times are estimates based on current factory capacity. "
            "Sourcy is not liable for delays caused by maritime congestion, customs "
            "inspections, or force majeure events. Sourcy will provide regular "
            "updates but shall not be held liable for delays beyond our control."
        ),
    },
    {
        "number": 6,
        "title": "CLIENT RESPONSIBILITIES",
        "text": (
            "The client must provide accurate delivery details, consignee "
            "information, and contact numbers. For countries requiring import "
            "certifications (e.g., FDA, CE, MSDS), the client must inform us in "
            "advance so the appropriate documentation can be arranged, which may "
            "incur additional cost or delay."
        ),
    },
    {
        "number": 7,
        "title": "INTELLECTUAL PROPERTY",
        "text": (
            "Custom finish formulations and designs developed for this quotation "
            "remain the property of the Client upon final payment completion."
        ),
    },
]


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------


def format_date(iso_date: str) -> str:
    """Convert '2026-04-13' to 'Apr 13, 2026'."""
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    return dt.strftime("%b %d, %Y")


def compute_heading(skus: list) -> tuple:
    """
    Determine the hero heading based on SKU descriptions.

    Returns (line1, line2) where line2 is accent-colored.
    """
    if len(skus) == 1:
        desc = skus[0]["description"]
        words = desc.split()
        if len(words) <= 2:
            return (desc, "Series")
        # Keep first word on line 1, rest as accent on line 2
        # For "Insulated Travel Tumbler" → "Insulated" / "Travel Tumbler"
        return (words[0], " ".join(words[1:]))

    # Multiple SKUs — check if same category
    descriptions = [s["description"] for s in skus]
    # Simple heuristic: find common words
    word_sets = [set(d.lower().split()) for d in descriptions]
    common = word_sets[0]
    for ws in word_sets[1:]:
        common = common & ws

    meaningful = common - {"and", "the", "for", "with", "of", "a", "an"}
    if meaningful:
        # Related products — use common theme
        common_word = max(meaningful, key=len)
        return ("Product", f"{common_word.title()} Collection")

    return ("Sourcing", "Proposal")


def count_unique_suppliers(skus: list) -> int:
    """Count unique supplier_ids across all options."""
    supplier_ids = set()
    for sku in skus:
        for opt in sku.get("options", []):
            sid = opt.get("supplier_id")
            if sid:
                supplier_ids.add(sid)
    # If no supplier_ids in data, count options as proxy
    return len(supplier_ids) if supplier_ids else sum(
        len(s.get("options", [])) for s in skus
    )


def _round_to_clean(amount: int) -> int:
    """Round to a clean display number.
    < 1,000     → round to nearest 100
    1,000-9,999 → round to nearest 500
    10,000+     → round to nearest 1,000
    """
    if amount < 1_000:
        return round(amount / 100) * 100
    if amount < 10_000:
        return round(amount / 500) * 500
    return round(amount / 1_000) * 1_000


def format_total(amount: int) -> str:
    """Format large numbers: $120,000 → $120K, $1,200 stays as-is."""
    if amount >= 10_000:
        k = amount / 1000
        if k == int(k):
            return f"${int(k)}K"
        return f"${k:.1f}K"
    return f"${amount:,}"


def compute_estimated_total(skus: list) -> str:
    """Compute price range × qty as display string with clean rounding."""
    all_prices = []
    total_qty = 0

    for sku in skus:
        qty = sku.get("customer_quantity", 0)
        total_qty += qty
        for opt in sku.get("options", []):
            price = opt.get("fob_price_usd")
            if price is not None:
                all_prices.append(price)

    if not all_prices or total_qty == 0:
        return "TBD"

    min_price = min(all_prices)
    max_price = max(all_prices)

    raw_min = min_price * total_qty
    raw_max = max_price * total_qty

    # Round down for min, round up for max → clean display numbers
    min_total = _round_to_clean(math.floor(raw_min))
    max_total = _round_to_clean(math.ceil(raw_max))

    if min_total == max_total:
        return format_total(min_total)

    return f"{format_total(min_total)} \u2014 {format_total(max_total)}"


def paginate(skus: list) -> list:
    """
    Split SKU options into pages.

    Returns a list of page dicts, each with:
      - sku_number, description, options (subset)

    Page 1 gets up to OPTIONS_PER_PAGE1 options from the first SKU.
    Continuation pages get up to OPTIONS_PER_CONTINUATION each.
    """
    pages = []

    for i, sku in enumerate(skus):
        options = sku.get("options", [])
        sku_num = sku.get("sku_number", i + 1)
        desc = sku.get("description", f"SKU {sku_num}")

        if i == 0:
            # First SKU — page 1 has hero, so fewer options fit
            limit = OPTIONS_PER_PAGE1
        else:
            limit = OPTIONS_PER_CONTINUATION

        # First chunk
        chunk = options[:limit]
        pages.append({
            "sku_number": sku_num,
            "description": desc,
            "options": chunk,
        })

        # Overflow chunks
        remaining = options[limit:]
        while remaining:
            chunk = remaining[:OPTIONS_PER_CONTINUATION]
            remaining = remaining[OPTIONS_PER_CONTINUATION:]
            pages.append({
                "sku_number": sku_num,
                "description": f"{desc} (continued)",
                "options": chunk,
            })

    return pages


# ---------------------------------------------------------------------------
# JSON Output
# ---------------------------------------------------------------------------

# Fields to strip from options in customer-facing JSON
_INTERNAL_OPTION_FIELDS = {
    "supplier_id", "supplier_name", "product_url", "platform",
    "supplier_price_usd", "selection_reason", "product_id",
}

# Fields to keep in customer-facing option JSON
_CUSTOMER_OPTION_FIELDS = {
    "option_label", "product_name", "image_url", "specs_text",
    "fob_price_usd", "moq", "moq_unit", "remarks", "quantity",
}


def generate_customer_json(data: dict) -> dict:
    """Generate customer-facing JSON output (no internal metadata)."""
    skus = data.get("skus", [])

    # Compute summary stats
    all_prices = []
    total_qty = 0
    for sku in skus:
        qty = sku.get("customer_quantity", 0)
        total_qty += qty
        for opt in sku.get("options", []):
            price = opt.get("fob_price_usd")
            if price is not None:
                all_prices.append(price)

    est_min = math.floor(min(all_prices) * total_qty) if all_prices and total_qty else 0
    est_max = math.ceil(max(all_prices) * total_qty) if all_prices and total_qty else 0

    # Build sanitized SKUs
    clean_skus = []
    for sku in skus:
        clean_options = []
        for opt in sku.get("options", []):
            clean_opt = {k: v for k, v in opt.items() if k in _CUSTOMER_OPTION_FIELDS}
            clean_options.append(clean_opt)
        clean_skus.append({
            "sku_number": sku.get("sku_number"),
            "description": sku.get("description"),
            "customer_quantity": sku.get("customer_quantity"),
            "options": clean_options,
        })

    # Customer info
    customer = {"company_name": data.get("customer", {}).get("company_name", "Customer")}
    delivery_country = data.get("customer", {}).get("delivery_country")
    if not delivery_country:
        delivery_country = data.get("customer", {}).get("delivery_address", {}).get("country")
    if delivery_country:
        customer["delivery_country"] = delivery_country

    return {
        "quotation_id": data.get("quotation_id"),
        "date": data.get("date"),
        "valid_till": data.get("valid_till"),
        "customer": customer,
        "account_manager": {
            "name": DEFAULT_ACCOUNT_MANAGER["name"],
            "title": DEFAULT_ACCOUNT_MANAGER["title"],
        },
        "skus": clean_skus,
        "summary": {
            "supplier_count": count_unique_suppliers(skus),
            "lead_time_days": data.get("lead_time_days"),
            "estimated_total_display": compute_estimated_total(skus),
            "estimated_total_min": est_min,
            "estimated_total_max": est_max,
        },
    }


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_html(data: dict) -> str:
    """Render the Jinja2 template with quotation data."""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=False,
    )
    template = env.get_template(TEMPLATE_FILE)

    skus = data.get("skus", [])
    pages = paginate(skus)
    heading_line1, heading_line2 = compute_heading(skus)

    # T&C split into left/right columns
    tc = data.get("terms_and_conditions", TERMS_AND_CONDITIONS)
    mid = (len(tc) + 1) // 2
    terms_left = tc[:mid]
    terms_right = tc[mid:]

    # Product pages + 1 T&C page
    total_pages = len(pages) + 1

    lead_time = data.get("lead_time_days")
    if lead_time:
        lead_time_display = f"{lead_time} Days"
    else:
        lead_time_display = "TBD"

    context = {
        "quotation_id": data.get("quotation_id", ""),
        "date_formatted": format_date(data.get("date", datetime.now().strftime("%Y-%m-%d"))),
        "valid_till_formatted": format_date(data.get("valid_till", "")),
        "heading_line1": heading_line1,
        "heading_line2": heading_line2,
        "customer_name": data.get("customer", {}).get("company_name", "Customer"),
        "customer_description": data.get("customer", {}).get(
            "description", ""
        ),
        "account_manager": DEFAULT_ACCOUNT_MANAGER,  # Always Michael Angaa
        "supplier_count": count_unique_suppliers(skus),
        "lead_time_display": lead_time_display,
        "estimated_total_display": compute_estimated_total(skus),
        "pages": pages,
        "total_pages": total_pages,
        "terms_left": terms_left,
        "terms_right": terms_right,
        "support_email": data.get("support_email", DEFAULT_SUPPORT_EMAIL),
        "company_legal_name": data.get("company_legal_name", DEFAULT_LEGAL_NAME),
        "current_year": datetime.now().year,
    }

    return template.render(**context)


async def render_pdf(html: str, output_path: str) -> None:
    """Render HTML string to PDF using Playwright."""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        await page.set_content(html, wait_until="networkidle")

        await page.pdf(
            path=output_path,
            format="A4",
            print_background=True,
            margin={
                "top": "0mm",
                "right": "0mm",
                "bottom": "0mm",
                "left": "0mm",
            },
        )

        await browser.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate a Sourcy quotation PDF from JSON data."
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to quotation JSON data file",
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        help="Output PDF file path",
    )
    parser.add_argument(
        "--html-only",
        action="store_true",
        help="Output rendered HTML instead of PDF (for debugging)",
    )
    parser.add_argument(
        "--json-output", "-j",
        default=None,
        help="Override path for customer-facing JSON output (default: same as PDF with .json extension)",
    )

    args = parser.parse_args()

    # Load input data
    with open(args.input, "r") as f:
        data = json.load(f)

    # Render HTML
    html = render_html(data)

    if args.html_only:
        output_path = args.output.replace(".pdf", ".html")
        with open(output_path, "w") as f:
            f.write(html)
        print(f"HTML written to {output_path}")
        return

    # Render PDF
    asyncio.run(render_pdf(html, args.output))
    print(f"PDF written to {args.output}")

    # Generate customer-facing JSON alongside the PDF
    customer_json = generate_customer_json(data)
    json_path = args.json_output or args.output.replace(".pdf", ".json")
    with open(json_path, "w") as f:
        json.dump(customer_json, f, indent=2, ensure_ascii=False)
    print(f"JSON written to {json_path}")


if __name__ == "__main__":
    main()
