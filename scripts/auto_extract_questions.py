"""
Automatically extract question boundaries from PDFs.
For PDFs with embedded text: parse question headers from text.
For scanned-only PDFs: extract page images for visual analysis.
Outputs a JSON mapping of questions to page ranges.
"""
import fitz
import json
import re
import os
import sys

def extract_questions_from_pdf(pdf_path):
    """Extract question text and page boundaries from a PDF."""
    doc = fitz.open(pdf_path)
    total_pages = doc.page_count

    results = {
        "file": os.path.basename(pdf_path),
        "total_pages": total_pages,
        "questions": [],
        "has_text": False,
        "needs_visual_review": False
    }

    # First pass: check which pages have text
    page_texts = []
    text_pages = 0
    for i in range(total_pages):
        page = doc[i]
        text = page.get_text().strip()
        page_texts.append(text)
        if text and len(text) > 50:
            text_pages += 1

    results["has_text"] = text_pages > total_pages * 0.1

    # Try to extract question headers from text
    # Common patterns in test papers:
    # "Q.1)", "1.a)", "Q. 1", "Section A", "Section B"
    # Level Up: "Q.1) ...", "1.a) ...", printed in top portion
    # L2A: similar pattern
    # Forum IAS: similar

    question_pattern = re.compile(
        r'(?:^|\n)\s*(?:'
        r'Q\.?\s*(\d+)\s*[)\.]|'  # Q.1) or Q1.
        r'(\d+)\s*[.]\s*([a-e])\s*[)\]]|'  # 1.a) or 1.a]
        r'(\d+)\s*([a-e])\s*[)\]]|'  # 1a)
        r'Section\s+([AB])'  # Section A/B
        r')',
        re.IGNORECASE | re.MULTILINE
    )

    # Also look for marks indicators
    marks_pattern = re.compile(r'\(?\s*(\d+)\s*[Mm]arks?\s*\)?')

    # More specific patterns for Level Up IAS headers
    levelup_q_pattern = re.compile(
        r'(?:^|\n)\s*(?:Q\.?\s*)?(\d+)\s*[.)]\s*(?:\(([a-e])\)\s*)?(.+?)(?:\s*\(\s*\d+\s*[Mm]arks?\s*\))?$',
        re.MULTILINE
    )

    # Simple pattern: look for question/sub-question markers at start of text blocks
    simple_q_pattern = re.compile(
        r'^\s*(\d+)\s*[.)\]]\s*([a-e])?\s*[.)\]]?\s*(.{10,100}?)(?:\s*\(\s*\d+\s*[Mm]arks?\s*\))?\s*$',
        re.MULTILINE
    )

    found_questions = []

    for page_idx, text in enumerate(page_texts):
        if not text or len(text) < 20:
            continue

        # Check for Section markers
        section_match = re.search(r'Section\s+([AB])', text, re.IGNORECASE)
        if section_match:
            found_questions.append({
                "page": page_idx + 1,
                "type": "section",
                "section": section_match.group(1).upper(),
                "raw": section_match.group(0).strip()
            })

        # Check for question headers - look at first 500 chars of page
        header_text = text[:500]

        # Pattern: "Q.N)" or "N.x)" at the beginning
        q_matches = re.finditer(
            r'(?:Q\.?\s*)?(\d+)\s*[.)]\s*(?:\(?([a-e])\)?\s*[.)]\s*)?(.{5,200}?)(?:\s*(?:10x5=50|\(\s*\d+\s*[Mm]arks?\s*\)|$))',
            header_text,
            re.MULTILINE
        )

        for m in q_matches:
            q_num = m.group(1)
            sub_part = m.group(2) if m.group(2) else ""
            q_text = m.group(3).strip() if m.group(3) else ""

            # Filter out noise - question numbers should be 1-8
            if q_num and int(q_num) >= 1 and int(q_num) <= 8:
                # Clean up question text
                q_text = re.sub(r'\s+', ' ', q_text).strip()
                if len(q_text) > 5 and not q_text.startswith('http'):
                    found_questions.append({
                        "page": page_idx + 1,
                        "type": "question",
                        "question_num": int(q_num),
                        "sub_part": sub_part.lower() if sub_part else "",
                        "text": q_text,
                        "raw": m.group(0).strip()[:200]
                    })

    # Deduplicate and sort by page
    seen = set()
    unique_questions = []
    for q in found_questions:
        key = (q["page"], q.get("question_num", ""), q.get("sub_part", ""))
        if key not in seen:
            seen.add(key)
            unique_questions.append(q)

    unique_questions.sort(key=lambda x: x["page"])
    results["questions"] = unique_questions

    if len(unique_questions) < 5:
        results["needs_visual_review"] = True

    doc.close()
    return results


def process_directory(downloads_dir):
    """Process all PDFs in the downloads directory."""
    all_results = {}

    for year_dir in sorted(os.listdir(downloads_dir)):
        year_path = os.path.join(downloads_dir, year_dir)
        if not os.path.isdir(year_path):
            continue

        year_results = {}
        for pdf_file in sorted(os.listdir(year_path)):
            if not pdf_file.endswith('.pdf'):
                continue

            pdf_path = os.path.join(year_path, pdf_file)
            print(f"\nProcessing: {year_dir}/{pdf_file}")

            try:
                result = extract_questions_from_pdf(pdf_path)
                year_results[pdf_file] = result

                print(f"  Pages: {result['total_pages']}, Has text: {result['has_text']}")
                print(f"  Questions found: {len(result['questions'])}")
                if result['needs_visual_review']:
                    print(f"  ⚠ NEEDS VISUAL REVIEW")
                for q in result['questions']:
                    if q['type'] == 'question':
                        print(f"    Page {q['page']}: Q{q['question_num']}{q['sub_part']}) {q['text'][:80]}")
                    elif q['type'] == 'section':
                        print(f"    Page {q['page']}: --- {q['raw']} ---")
            except Exception as e:
                print(f"  ERROR: {e}")
                year_results[pdf_file] = {"error": str(e)}

        all_results[year_dir] = year_results

    return all_results


if __name__ == "__main__":
    base_dir = sys.argv[1] if len(sys.argv) > 1 else "downloads"
    results = process_directory(base_dir)

    # Save results
    output_path = "data/extracted_questions.json"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n\nResults saved to {output_path}")

    # Summary
    total_pdfs = sum(len(v) for v in results.values())
    needs_review = sum(
        1 for year in results.values()
        for pdf in year.values()
        if isinstance(pdf, dict) and pdf.get('needs_visual_review')
    )
    print(f"\nTotal PDFs processed: {total_pdfs}")
    print(f"Need visual review: {needs_review}")
