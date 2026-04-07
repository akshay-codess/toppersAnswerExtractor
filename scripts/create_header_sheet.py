"""
Create a contact sheet of page headers from a PDF.
Crops the top ~15% of each page to show question headers.
Arranges them in a grid for quick visual scanning.
"""
import fitz
import sys
import os
from PIL import Image

pdf_path = sys.argv[1]
output_path = sys.argv[2] if len(sys.argv) > 2 else "header_sheet.png"
start_page = int(sys.argv[3]) if len(sys.argv) > 3 else 2  # Skip cover pages

doc = fitz.open(pdf_path)
total_pages = doc.page_count

# Settings
CROP_PERCENT = 0.15  # Top 15% of each page
COLS = 4
DPI = 150
THUMB_WIDTH = 400

headers = []
page_nums = []

for i in range(start_page, total_pages):
    page = doc[i]
    mat = fitz.Matrix(DPI/72, DPI/72)
    pix = page.get_pixmap(matrix=mat)

    # Convert to PIL
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

    # Crop top portion
    crop_height = int(img.height * CROP_PERCENT)
    cropped = img.crop((0, 0, img.width, crop_height))

    # Resize to fixed width
    ratio = THUMB_WIDTH / cropped.width
    new_height = int(cropped.height * ratio)
    cropped = cropped.resize((THUMB_WIDTH, new_height), Image.LANCZOS)

    headers.append(cropped)
    page_nums.append(i + 1)

doc.close()

if not headers:
    print("No pages to process")
    sys.exit(1)

# Create contact sheet
ROWS = (len(headers) + COLS - 1) // COLS
thumb_h = headers[0].height
LABEL_H = 20
PADDING = 5

sheet_w = COLS * (THUMB_WIDTH + PADDING) + PADDING
sheet_h = ROWS * (thumb_h + LABEL_H + PADDING) + PADDING

sheet = Image.new('RGB', (sheet_w, sheet_h), 'white')

from PIL import ImageDraw, ImageFont

draw = ImageDraw.Draw(sheet)

for idx, (header, page_num) in enumerate(zip(headers, page_nums)):
    row = idx // COLS
    col = idx % COLS
    x = col * (THUMB_WIDTH + PADDING) + PADDING
    y = row * (thumb_h + LABEL_H + PADDING) + PADDING

    # Draw page number label
    draw.text((x + 5, y), f"Page {page_num}", fill='red')

    # Paste header
    sheet.paste(header, (x, y + LABEL_H))

os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
sheet.save(output_path, quality=85)
print(f"Contact sheet saved: {output_path} ({sheet_w}x{sheet_h})")
print(f"Pages {start_page+1}-{total_pages} ({len(headers)} headers)")
