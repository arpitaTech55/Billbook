"""Creates a fake invoice image for a quick demo: python make_sample.py"""
from PIL import Image, ImageDraw, ImageFont
from app.validate import check_digit
g = "07ABCDE1234F1Z" + check_digit("07ABCDE1234F1Z")
text = f"""Sharma Traders
GSTIN: {g}
Invoice No: ST/101
Date: 12/12/2026
1 Notebook 10 50.00 500.00
Taxable Value 500.00
CGST 9% 45.00
SGST 9% 45.00
Grand Total 590.00"""
im = Image.new("RGB", (1400, 900), "white")
ImageDraw.Draw(im).multiline_text((60, 60), text, fill="black", font=ImageFont.load_default(44), spacing=20)
im.save("demo_invoice.png")
print("Saved demo_invoice.png")
