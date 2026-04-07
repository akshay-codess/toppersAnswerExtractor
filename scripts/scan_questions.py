"""
Extract the top 30% of each page and create a single tall strip.
The question text appears just below the LevelUp IAS letterhead,
so we need a larger crop.
"""
import fitz
import sys
import os
from PIL import Image, ImageDraw

pdf_path = sys.argv[1]
output_dir = sys.argv[2] if len(sys.argv) > 2 else "temp_images/scan"
start_page = int(sys.argv[3]) if len(sys.argv) > 3 else 2

doc = fitz.open(pdf_path)
total_pages = doc.page_count

os.makedirs(output_dir, exist_ok=True)

CROP_PERCENT = 0.30  # Top 30%
DPI = 200
STRIP_WIDTH = 900
BATCH = 8

for batch_start in range(start_page, total_pages, BATCH):
    batch_end = min(batch_start + BATCH, total_pages)
    strips = []

    for i in range(batch_start, batch_end):
        page = doc[i]
        mat = fitz.Matrix(DPI/72, DPI/72)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        # Crop top 30%
        crop_height = int(img.height * CROP_PERCENT)
        cropped = img.crop((0, 0, img.width, crop_height))

        # Resize
        ratio = STRIP_WIDTH / cropped.width
        new_height = int(cropped.height * ratio)
        cropped = cropped.resize((STRIP_WIDTH, new_height), Image.LANCZOS)

        # Add page label
        labeled = Image.new('RGB', (STRIP_WIDTH, new_height + 22), (255, 255, 230))
        draw = ImageDraw.Draw(labeled)
        draw.text((5, 2), f"=== PAGE {i+1} ===", fill='red')
        labeled.paste(cropped, (0, 22))
        strips.append(labeled)

    # Stack
    total_h = sum(s.height for s in strips) + 3 * len(strips)
    sheet = Image.new('RGB', (STRIP_WIDTH, total_h), 'white')
    y = 0
    for s in strips:
        sheet.paste(s, (0, y))
        y += s.height + 3

    out_path = os.path.join(output_dir, f"scan_{batch_start+1:03d}_{batch_end:03d}.png")
    sheet.save(out_path, quality=90)
    print(f"Saved: {out_path}")

doc.close()
print("Done!")
