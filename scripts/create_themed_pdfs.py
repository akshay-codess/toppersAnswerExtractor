"""
Create themed PDFs from topper answer copies.
Reads question_mappings.json and splits/combines PDFs by theme and year.

Output structure:
  output/{year}/{theme_id}/
    {theme_name}.pdf  - Combined PDF with all toppers' answers for this theme
"""
import fitz
import json
import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch, cm
from reportlab.lib.colors import HexColor
import io

DOWNLOADS_DIR = "downloads"
OUTPUT_DIR = "output"
DATA_DIR = "data"


def load_themes():
    """Load theme definitions."""
    with open(os.path.join(DATA_DIR, "themes.json"), 'r', encoding='utf-8') as f:
        return json.load(f)


def load_mappings():
    """Load question-to-page mappings."""
    with open(os.path.join(DATA_DIR, "question_mappings.json"), 'r', encoding='utf-8') as f:
        return json.load(f)


def create_cover_page(theme_id, theme_name, year, paper, toppers_info):
    """Create a cover page for a themed PDF."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Background
    c.setFillColor(HexColor('#1a237e'))
    c.rect(0, height - 200, width, 200, fill=1)

    # Title
    c.setFillColor(HexColor('#ffffff'))
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(width/2, height - 80, "UPSC Anthropology")
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(width/2, height - 115, f"Toppers' Answer Compilation")

    # Year and Paper
    c.setFillColor(HexColor('#ffeb3b'))
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(width/2, height - 155, f"Year: {year} | {paper}")

    # Theme name
    c.setFillColor(HexColor('#ffffff'))
    c.setFont("Helvetica", 16)
    c.drawCentredString(width/2, height - 185, f"Theme: {theme_name}")

    # Theme ID
    c.setFillColor(HexColor('#333333'))
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width/2, height - 230, f"Theme Code: {theme_id}")

    # Toppers list
    y_pos = height - 290
    c.setFont("Helvetica-Bold", 16)
    c.setFillColor(HexColor('#1a237e'))
    c.drawString(60, y_pos, "Toppers Featured in this Compilation:")
    y_pos -= 30

    c.setFont("Helvetica", 13)
    c.setFillColor(HexColor('#333333'))
    for topper in toppers_info:
        name = topper['name']
        rank = topper['rank']
        source = topper['source']
        questions = ", ".join(topper['questions'])
        c.drawString(80, y_pos, f"• {name} ({rank}) - {source}")
        y_pos -= 20
        c.setFont("Helvetica-Oblique", 11)
        c.setFillColor(HexColor('#666666'))
        c.drawString(100, y_pos, f"Questions: {questions}")
        c.setFont("Helvetica", 13)
        c.setFillColor(HexColor('#333333'))
        y_pos -= 30

    # Footer
    c.setFont("Helvetica-Oblique", 10)
    c.setFillColor(HexColor('#999999'))
    c.drawCentredString(width/2, 50, "Compiled from freely available coaching test series answer copies")
    c.drawCentredString(width/2, 35, "For educational purposes only")

    c.save()
    buf.seek(0)
    return buf


def create_separator_page(topper_name, rank, source, question_text, question_num):
    """Create a separator page between different toppers' answers."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header bar
    c.setFillColor(HexColor('#e8eaf6'))
    c.rect(0, height - 120, width, 120, fill=1)

    c.setFillColor(HexColor('#1a237e'))
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width/2, height - 45, f"{topper_name} ({rank})")

    c.setFont("Helvetica", 14)
    c.setFillColor(HexColor('#333333'))
    c.drawCentredString(width/2, height - 70, f"Source: {source}")

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(HexColor('#1a237e'))
    c.drawCentredString(width/2, height - 100, f"Question {question_num}")

    # Question text
    c.setFont("Helvetica", 12)
    c.setFillColor(HexColor('#333333'))

    # Word wrap the question text
    words = question_text.split()
    lines = []
    current_line = ""
    for word in words:
        test_line = current_line + " " + word if current_line else word
        if c.stringWidth(test_line, "Helvetica", 12) < width - 120:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)

    y_pos = height - 160
    for line in lines:
        c.drawCentredString(width/2, y_pos, line)
        y_pos -= 18

    c.save()
    buf.seek(0)
    return buf


def process_year(year, year_data, themes):
    """Process all PDFs for a given year and create themed outputs."""
    year_str = str(year)
    print(f"\n{'='*60}")
    print(f"Processing Year: {year}")
    print(f"{'='*60}")

    # Collect all attempted questions grouped by theme
    theme_questions = {}  # theme_id -> list of {topper, rank, source, q_num, q_text, pdf_file, pages}

    for pdf_file, pdf_data in year_data.items():
        topper = pdf_data['topper']
        rank = pdf_data['rank']
        source = pdf_data['source']
        paper = pdf_data.get('paper', 'Paper 1')

        for q in pdf_data.get('questions', []):
            if not q.get('attempted', False):
                continue

            theme_id = q['theme']
            if theme_id not in theme_questions:
                theme_questions[theme_id] = []

            theme_questions[theme_id].append({
                'topper': topper,
                'rank': rank,
                'source': source,
                'paper': paper,
                'q_num': q['q'],
                'q_text': q['text'],
                'pdf_file': pdf_file,
                'pages': q['pages'],
                'marks': q.get('marks', 0)
            })

    # Create output PDFs for each theme
    for theme_id, questions in sorted(theme_questions.items()):
        # Determine paper from theme_id
        paper_label = "Paper 1" if theme_id.startswith("P1_") else "Paper 2"

        # Get theme name
        paper_key = "paper1" if theme_id.startswith("P1_") else "paper2"
        theme_info = themes.get(paper_key, {}).get(theme_id, {})
        theme_name = theme_info.get('name', theme_id)

        print(f"\n  Theme: {theme_name} ({theme_id})")
        print(f"  Questions: {len(questions)} from {len(set(q['topper'] for q in questions))} toppers")

        # Create output directory
        out_dir = os.path.join(OUTPUT_DIR, year_str, theme_id)
        os.makedirs(out_dir, exist_ok=True)

        # Build toppers info for cover page
        toppers_dict = {}
        for q in questions:
            key = q['topper']
            if key not in toppers_dict:
                toppers_dict[key] = {
                    'name': q['topper'],
                    'rank': q['rank'],
                    'source': q['source'],
                    'questions': []
                }
            toppers_dict[key]['questions'].append(f"Q{q['q_num']} ({q['marks']}m)")

        toppers_info = list(toppers_dict.values())

        # Create the combined PDF
        output_pdf = fitz.open()

        # Add cover page
        cover_buf = create_cover_page(theme_id, theme_name, year, paper_label, toppers_info)
        cover_doc = fitz.open("pdf", cover_buf.read())
        output_pdf.insert_pdf(cover_doc)
        cover_doc.close()

        # Add questions from each topper
        for q in questions:
            # Add separator page
            sep_buf = create_separator_page(
                q['topper'], q['rank'], q['source'],
                q['q_text'], q['q_num']
            )
            sep_doc = fitz.open("pdf", sep_buf.read())
            output_pdf.insert_pdf(sep_doc)
            sep_doc.close()

            # Extract pages from source PDF
            src_pdf_path = os.path.join(DOWNLOADS_DIR, year_str, q['pdf_file'])
            if not os.path.exists(src_pdf_path):
                print(f"    WARNING: Source PDF not found: {src_pdf_path}")
                continue

            src_doc = fitz.open(src_pdf_path)
            for page_num in q['pages']:
                if page_num <= src_doc.page_count:
                    output_pdf.insert_pdf(src_doc, from_page=page_num-1, to_page=page_num-1)

            src_doc.close()
            print(f"    Added Q{q['q_num']} from {q['topper']} (pages {q['pages']})")

        # Save output PDF
        safe_name = theme_name.replace('/', '_').replace('\\', '_').replace(':', '_')
        out_path = os.path.join(out_dir, f"{year}_{safe_name}.pdf")
        output_pdf.save(out_path)
        output_pdf.close()

        page_count = fitz.open(out_path).page_count
        print(f"    Saved: {out_path} ({page_count} pages)")


def main():
    themes = load_themes()
    mappings = load_mappings()

    for year, year_data in sorted(mappings.items()):
        process_year(year, year_data, themes)

    print(f"\n\n{'='*60}")
    print("All themed PDFs created successfully!")
    print(f"Output directory: {OUTPUT_DIR}/")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
