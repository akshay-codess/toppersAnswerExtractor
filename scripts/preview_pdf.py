import fitz
from PIL import Image
import sys

pdf_path = sys.argv[1]
doc = fitz.open(pdf_path)
print(f"Pages: {doc.page_count}")

for i in range(min(3, doc.page_count)):
    page = doc[i]
    mat = fitz.Matrix(150/72, 150/72)
    pix = page.get_pixmap(matrix=mat)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    out = f"temp_images/output_preview_{i+1}.png"
    img.save(out)
    print(f"Saved: {out}")

doc.close()
