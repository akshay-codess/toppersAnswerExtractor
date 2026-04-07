import fitz
import sys

# Extract ALL text from a PDF
pdf_path = sys.argv[1]
doc = fitz.open(pdf_path)
print(f"File: {pdf_path}")
print(f"Total pages: {doc.page_count}")

all_text = []
for i in range(doc.page_count):
    page = doc[i]
    text = page.get_text().strip()
    if text:
        all_text.append(f"[Page {i+1}] {text}")

doc.close()

full = "\n".join(all_text)
# Print first 5000 chars
try:
    print(full[:5000])
except UnicodeEncodeError:
    print(full.encode('ascii', 'replace').decode('ascii')[:5000])
