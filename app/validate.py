import re
CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")

def check_digit(first14):
    total = 0
    for i, c in enumerate(first14):
        p = CHARS.index(c) * (1 if i % 2 == 0 else 2)
        total += p // 36 + p % 36
    return CHARS[(36 - total % 36) % 36]

def valid_gstin(g):
    return bool(GSTIN.fullmatch(g or "")) and check_digit(g[:14]) == g[14]

def num(v):
    try: return float(str(v).replace(",", ""))
    except ValueError: return 0.0

def validate(d):
    issues = []
    add = lambda field, msg: issues.append({"field": field, "message": msg})
    for f in ("vendor", "invoice_no", "date"):
        if not d.get(f): add(f, f"{f.replace('_', ' ').capitalize()} is missing")
    if not valid_gstin(d.get("gstin")): add("gstin", "GSTIN format or check digit is wrong")
    buyer = d.get("buyer_gstin")
    if buyer and not valid_gstin(buyer): add("buyer_gstin", "Buyer GSTIN is invalid")
    cgst, sgst, igst = (num(d.get(k)) for k in ("cgst", "sgst", "igst"))
    if igst and (cgst or sgst): add("igst", "IGST cannot appear with CGST/SGST")
    if abs(cgst - sgst) > 0.05: add("cgst", "CGST and SGST should be equal")
    seller = d.get("gstin") or ""
    if valid_gstin(seller) and valid_gstin(buyer):
        same = seller[:2] == buyer[:2]
        if same and igst: add("igst", "Same-state supply normally uses CGST and SGST, not IGST. Check place of supply")
        if not same and (cgst or sgst): add("cgst", "Inter-state supply normally uses IGST. Check place of supply")
    items = d.get("items") or []
    if items and abs(sum(num(i.get("amount")) for i in items) - num(d.get("taxable"))) > 1:
        add("taxable", "Line items do not add up to the taxable value")
    if not num(d.get("total")) or abs(num(d.get("taxable")) + cgst + sgst + igst - num(d.get("total"))) > 1:
        add("total", "Taxable value plus tax does not match the total")
    return issues
