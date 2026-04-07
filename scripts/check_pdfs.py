import fitz
import os

base = "C:/Users/Akshay/Desktop/Personal/toppersAnswerExtractor/downloads"

for year_dir in sorted(os.listdir(base)):
    year_path = os.path.join(base, year_dir)
    if not os.path.isdir(year_path):
        continue
    print(f"\n{'='*60}")
    print(f"YEAR: {year_dir}")
    print(f"{'='*60}")
    for f in sorted(os.listdir(year_path)):
        if f.endswith('.pdf'):
            fpath = os.path.join(year_path, f)
            try:
                doc = fitz.open(fpath)
                page_count = doc.page_count
                # Check first page for text
                has_text = False
                sample_text = ""
                for i in range(min(3, page_count)):
                    text = doc[i].get_text().strip()
                    if text:
                        has_text = True
                        sample_text = text[:200]
                        break
                doc.close()
                size_mb = os.path.getsize(fpath) / (1024*1024)
                print(f"\n  {f}")
                print(f"    Pages: {page_count}, Size: {size_mb:.1f}MB")
                if has_text:
                    print(f"    Text extractable: YES")
                    print(f"    Sample: {sample_text[:150]}...")
                else:
                    print(f"    Text extractable: NO (scanned images)")
            except Exception as e:
                print(f"\n  {f} - ERROR: {e}")
