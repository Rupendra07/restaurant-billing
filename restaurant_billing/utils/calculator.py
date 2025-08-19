import math

GST_DEFAULT = 0.05

def compute_line_total(price, qty, gst):
    subtotal = price * qty
    gst_amount = subtotal * (gst if gst is not None else GST_DEFAULT)
    return subtotal, gst_amount, subtotal + gst_amount

def compute_bill(items, discount_pct=0.0):
    # items: list of dicts with keys: item_name, price, qty, gst
    subtotal = 0.0
    gst_total = 0.0
    for it in items:
        s, g, _ = compute_line_total(it['price'], it['qty'], it.get('gst', GST_DEFAULT))
        subtotal += s
        gst_total += g
    discount_amount = (subtotal + gst_total) * (discount_pct/100.0)
    grand_total = max(0.0, (subtotal + gst_total) - discount_amount)
    return {
        'subtotal': round(subtotal,2),
        'gst_total': round(gst_total,2),
        'discount_pct': discount_pct,
        'discount_amount': round(discount_amount,2),
        'grand_total': round(grand_total,2)
    }
