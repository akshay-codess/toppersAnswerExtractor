"""Test EasyOCR on question header regions of PDF pages."""
import easyocr
import fitz
from PIL import Image
import io
import sys

reader = easyocr.Reader(['en'], gpu=False)

pdf_path = sys.argv[1]
page_num = int(sys.argv[2]) if len(sys.argv) > 2 else 3

doc = fitz.open(pdf_path)
page = doc[page_num - 1]

# Render page at 200 DPI
mat = fitz.Matrix(200/72, 200/72)
pix = page.get_pixmap(matrix=mat)
img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

# Crop top 20% for question header
crop_h = int(img.height * 0.20)
header = img.crop((0, 0, img.width, crop_h))

# Save for debugging
header.save("temp_images/ocr_test_header.png")

# OCR the header region
img_bytes = io.BytesIO()
header.save(img_bytes, format='PNG')
img_bytes.seek(0)

results = reader.readtext(img_bytes.getvalue())
print(f"Page {page_num} header OCR results:")
for (bbox, text, conf) in results:
    print(f"  [{conf:.2f}] {text}")

# Also OCR full page for comparison
print(f"\nFull page OCR (first 20 results):")
img_bytes2 = io.BytesIO()
img.save(img_bytes2, format='PNG')
img_bytes2.seek(0)
full_results = reader.readtext(img_bytes2.getvalue())
for i, (bbox, text, conf) in enumerate(full_results[:20]):
    y_pos = bbox[0][1]  # top Y coordinate
    print(f"  [{conf:.2f}] y={y_pos:.0f} | {text}")

doc.close()
