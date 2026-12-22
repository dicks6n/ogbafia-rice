"""What each kind of buyer sees on their own page."""
CHANNELS = {
    "schools": {
        "type": "school", "name": "Schools", "title": "Rice for schools, term by term",
        "intro": "Feed the whole school from one order. Pay by LPO, and set up a repeat delivery for each term.",
        "points": [("Pay by LPO", "Enter your LPO number at checkout and the order goes straight to the office."),
                   ("Plan by term", "Ask for one quote covering the full term and choose your delivery dates."),
                   ("50 kg sacks", "High-yielding non-aromatic rice keeps the cost per plate down.")],
        "slugs": ["komboka", "bw-196", "ir-2793-80-1"], "planner": True, "action": "quote"},
    "traders": {
        "type": "trader", "name": "Traders", "title": "Wholesale rice for traders",
        "intro": "Buy by the sack or the lorry, mix varieties freely, and the discount follows the total weight.",
        "points": [("Mix and match", "Every variety in the order counts towards the volume discount."),
                   ("One order sheet", "Fill in sacks for every variety on a single page."),
                   ("Trade board", "Post what you need, or what you have to sell, for others to answer.")],
        "slugs": ["basmati-370", "komboka", "ir-2793-80-1"], "action": "sheet"},
    "shops": {
        "type": "shop", "name": "Shops", "title": "Stock your shop with Kenyan rice",
        "intro": "Retail packs of 1, 2 and 5 kg ready for the shelf, and sacks if you weigh out your own.",
        "points": [("Shelf-ready packs", "Order 1, 2, 5 and 10 kg packs in any mix."),
                   ("Delivered to your door", "We deliver to all 47 counties."),
                   ("Quick reorder", "Repeat your last order from your account in one tap.")],
        "slugs": ["basmati-370", "komboka", "nerica-4"], "action": "shop"},
    "kiosks": {
        "type": "kiosk", "name": "Kiosks", "title": "Small orders for kiosks and dukas",
        "intro": "Start with a single 25 kg sack to weigh out, or a few 1 kg packs. There is no minimum order.",
        "points": [("No minimum", "Buy one pack if that is what you need today."),
                   ("Pay with M-Pesa", "Or pay cash when the rice arrives."),
                   ("Budget rice", "Broken rice and high-yield varieties suit customers buying by the cup.")],
        "slugs": ["komboka", "broken-pishori", "bw-196"], "action": "shop"},
    "supermarkets": {
        "type": "supermarket", "name": "Supermarkets", "title": "Supply for supermarkets",
        "intro": "Regular volumes across several branches, with every variety clearly named.",
        "points": [("Named varieties", "Each pack states the variety, not just “long grain”."),
                   ("Branch deliveries", "List your branches and we quote for each drop."),
                   ("A full range", "Aromatic, everyday and whole-grain rice from one supplier.")],
        "slugs": ["basmati-370", "brown-pishori", "komboka"], "action": "quote"},
    "exports": {
        "type": "exporter", "name": "Exports", "title": "Kenyan rice for export",
        "intro": "Aromatic Mwea-type rice for buyers abroad. Export orders are quoted one by one.",
        "points": [("Tell us the port", "Give the destination port and country and we quote to match."),
                   ("Your specification", "Send your limits for moisture, broken grain and packaging."),
                   ("Paperwork first", "Export permits and plant-health papers are agreed before you pay.")],
        "slugs": ["basmati-370", "basmati-217", "brown-pishori"], "action": "quote"},
}
