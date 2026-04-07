"""
OCR Pipeline: Extract question boundaries from PDF answer booklets.
Uses EasyOCR to read printed question headers from the top portion of each page.
"""
import easyocr
import fitz
from PIL import Image
import io
import json
import re
import os
import sys
import time

# Initialize EasyOCR reader (slow first time due to model loading)
print("Loading EasyOCR model...")
reader = easyocr.Reader(['en'], gpu=False, verbose=False)
print("Model loaded.")

def ocr_page_header(doc, page_idx, crop_percent=0.15, dpi=150):
    """OCR the top portion of a page and return detected text blocks."""
    page = doc[page_idx]
    mat = fitz.Matrix(dpi/72, dpi/72)
    pix = page.get_pixmap(matrix=mat)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

    # Crop top portion
    crop_h = int(img.height * crop_percent)
    header = img.crop((0, 0, img.width, crop_h))

    # OCR
    img_bytes = io.BytesIO()
    header.save(img_bytes, format='PNG')
    img_bytes.seek(0)

    results = reader.readtext(img_bytes.getvalue())
    return [(text, conf) for (bbox, text, conf) in results]


def find_question_in_text(text_blocks):
    """Parse OCR text blocks to find question markers."""
    # Combine all text
    full_text = " ".join([t for t, c in text_blocks if c > 0.3])

    # Look for question patterns
    patterns = [
        # "Q.1) (a) Question text... (20 marks)"
        r'Q\.?\s*(\d+)\s*[).]?\s*(?:\(?\s*([a-e])\s*\)?\.?\s*)?(.+?)(?:\s*\(\s*(\d+)\s*[Mm]arks?\s*\))?$',
        # "1.a) Question text (15 Marks)"
        r'(\d+)\s*[.)]\s*([a-e])\s*[).]?\s*(.+?)(?:\s*\(\s*(\d+)\s*[Mm]arks?\s*\))?$',
        # "Section A" or "Section B"
        r'(Section)\s+([AB])',
        # Just "Q.5) Answer the following..."
        r'Q\.?\s*(\d+)\s*[).]?\s*(.+?)(?:\s*(\d+x\d+=\d+))?$',
    ]

    # Also check individual text blocks for question markers
    for text, conf in text_blocks:
        if conf < 0.5:
            continue

        # Check for "Q.N)" pattern
        m = re.match(r'Q\.?\s*(\d+)\s*[).]?', text.strip())
        if m:
            q_num = int(m.group(1))
            if 1 <= q_num <= 8:
                # Found a question marker - look for sub-part and text in subsequent blocks
                return {"found": True, "q_num": q_num, "raw": full_text}

        # Check for "N.x)" sub-question pattern
        m = re.match(r'(\d+)\s*[.)]\s*([a-e])\s*[).]?', text.strip())
        if m:
            q_num = int(m.group(1))
            sub = m.group(2).lower()
            if 1 <= q_num <= 8:
                return {"found": True, "q_num": q_num, "sub_part": sub, "raw": full_text}

        # Check for Section marker
        m = re.match(r'Section\s+([AB])', text.strip(), re.IGNORECASE)
        if m:
            return {"found": True, "type": "section", "section": m.group(1).upper(), "raw": full_text}

    return {"found": False, "raw": full_text}


def process_pdf(pdf_path, skip_pages=2):
    """Process a PDF to extract question boundaries."""
    doc = fitz.open(pdf_path)
    total_pages = doc.page_count
    filename = os.path.basename(pdf_path)

    print(f"\nProcessing: {filename} ({total_pages} pages)")

    questions = []
    last_q = None

    for page_idx in range(skip_pages, total_pages):
        page_num = page_idx + 1

        # OCR header
        text_blocks = ocr_page_header(doc, page_idx)

        if not text_blocks:
            continue

        # Try to find question marker
        result = find_question_in_text(text_blocks)

        if result["found"]:
            q_info = {
                "page": page_num,
                "raw_text": result.get("raw", "")[:200]
            }

            if result.get("type") == "section":
                q_info["type"] = "section"
                q_info["section"] = result["section"]
                print(f"  Page {page_num}: === Section {result['section']} ===")
            else:
                q_info["type"] = "question"
                q_info["q_num"] = result.get("q_num", 0)
                q_info["sub_part"] = result.get("sub_part", "")
                q_label = f"Q{q_info['q_num']}"
                if q_info["sub_part"]:
                    q_label += f"({q_info['sub_part']})"
                print(f"  Page {page_num}: {q_label} - {result.get('raw', '')[:80]}")

            questions.append(q_info)

        # Progress indicator
        if (page_idx - skip_pages + 1) % 10 == 0:
            pct = (page_idx - skip_pages + 1) / (total_pages - skip_pages) * 100
            print(f"  ... {pct:.0f}% ({page_idx - skip_pages + 1}/{total_pages - skip_pages} pages)")

    doc.close()

    return {
        "file": filename,
        "total_pages": total_pages,
        "questions_found": questions
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ocr_pipeline.py <pdf_path_or_directory>")
        sys.exit(1)

    target = sys.argv[1]

    if os.path.isfile(target):
        result = process_pdf(target)
        print(f"\n\nFound {len(result['questions_found'])} question markers")
        # Save result
        out_path = f"data/ocr_{os.path.splitext(os.path.basename(target))[0]}.json"
        os.makedirs("data", exist_ok=True)
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Saved to {out_path}")

    elif os.path.isdir(target):
        all_results = {}
        for f in sorted(os.listdir(target)):
            if f.endswith('.pdf'):
                pdf_path = os.path.join(target, f)
                result = process_pdf(pdf_path)
                all_results[f] = result

        out_path = f"data/ocr_results_{os.path.basename(target)}.json"
        os.makedirs("data", exist_ok=True)
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        print(f"\nAll results saved to {out_path}")
