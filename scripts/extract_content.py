import fitz
import sys

# Extract detailed text from first N pages of a PDF
pdf_path = sys.argv[1]
n_pages = int(sys.argv[2]) if len(sys.argv) > 2 else 10

doc = fitz.open(pdf_path)
print(f"File: {pdf_path}")
print(f"Total pages: {doc.page_count}")
print()

for i in range(min(n_pages, doc.page_count)):
    page = doc[i]
    text = page.get_text()
    print(f"{'='*60}")
    print(f"PAGE {i+1}")
    print(f"{'='*60}")
    if text.strip():
        # Handle encoding
        try:
            print(text[:1000])
        except UnicodeEncodeError:
            print(text.encode('ascii', 'replace').decode('ascii')[:1000])
    else:
        print("[SCANNED IMAGE - No extractable text]")
    print()

doc.close()
