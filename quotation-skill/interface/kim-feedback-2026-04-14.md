---
date: 2026-04-14
source: Kim (Growth Head) feedback on quotation PDF prototype
---

# Kim's Feedback on Quotation PDF

## Remove
- SR title / heading intro paragraph
- Account manager card (organic leads, unknown intent)
- Number of sourced suppliers card
- Single lead time card (lead time is per-SKU, not global)
- "Approve Proposal" button (where does it lead?)
- "Further clarification" section referencing legal team (we don't have one + it implies human-in-loop, we want AI 24/7)

## Change
- Currency: show explicit "USD" / "HKD" / "PHP" — not just "$" symbol (ambiguous)
- MOQ: only show for customized items, not for non-custom
- Font colors: don't use grey for important info — make it readable
- Quotation ID and date: make larger/more prominent

## Add (match current quotation format)
- FOB/EXW price
- DDP price
- CBM (cubic meters)
- Other logistics fields from current format

## Architecture Change (from techie)
- Generate HTML quotation (not just PDF)
- HTML shared via link in concierge chat
- Customer can interact: express interest, request samples
- PDF = snapshot of the HTML (not primary output)
- Concierge bot delivers the link in chat
