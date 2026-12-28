from app.validate import validate, valid_gstin, check_digit
from app.extract import rules

G = "07ABCDE1234F1Z" + check_digit("07ABCDE1234F1Z")
TEXT = f"""Sharma Traders
GSTIN: {G}
Invoice No: ST/101
Date: 12/12/2026
1 Notebook 10 50.00 500.00
Taxable Value 500.00
CGST 9% 45.00
SGST 9% 45.00
Grand Total 590.00
"""
def test_extract_and_validate():
    d = rules(TEXT)
    assert d["total"] == "590.00" and len(d["items"]) == 1
    assert validate(d) == []

def test_bad_data_is_flagged():
    assert not valid_gstin("07ABCDE1234F1Z!")
    assert any(i["field"] == "total" for i in validate({**rules(TEXT), "total": "999"}))

def test_interstate_needs_igst():
    buyer = "27ABCDE1234F1Z" + check_digit("27ABCDE1234F1Z")
    issues = validate({**rules(TEXT), "buyer_gstin": buyer})
    assert any("Inter-state" in i["message"] for i in issues)
