import fitz
import sys
import os

pdf_path = sys.argv[1]
output_dir = sys.argv[2] if len(sys.argv) > 2 else "temp_images"
start_page = int(sys.argv[3]) if len(sys.argv) > 3 else 0
end_page = int(sys.argv[4]) if len(sys.argv) > 4 else 5

os.makedirs(output_dir, exist_ok=True)

doc = fitz.open(pdf_path)
print(f"Converting pages {start_page+1}-{min(end_page, doc.page_count)} of {doc.page_count} pages")

for i in range(start_page, min(end_page, doc.page_count)):
    page = doc[i]
    # Render at 150 DPI for readability
    mat = fitz.Matrix(150/72, 150/72)
    pix = page.get_pixmap(matrix=mat)
    img_path = os.path.join(output_dir, f"page_{i+1:03d}.png")
    pix.save(img_path)
    print(f"Saved: {img_path}")

doc.close()
print("Done!")
