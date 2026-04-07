# Toppers Answer Extractor

A PDF extraction and compilation tool for UPSC Anthropology answer booklets. It processes topper answer copies, identifies question boundaries using OCR, and compiles themed PDFs organized by syllabus topics.

## Workflow

1. **Download PDFs** - Topper answer booklets are downloaded into `downloads/` (organized by year)
2. **Analyze PDFs** - `auto_extract_questions.py` and `ocr_pipeline.py` extract question boundaries
3. **Map questions** - Manually maintain `question_mappings.json` linking questions to themes
4. **Compile themed PDFs** - `create_themed_pdfs.py` combines answers from multiple toppers into theme-wise PDFs

## Project Structure

```
scripts/              # Python scripts for processing
data/
  themes.json         # UPSC Anthropology syllabus themes (Paper 1 & 2)
  question_mappings.json  # Topper-wise question-to-theme mappings
  download_links.json     # Metadata and download links for source PDFs
downloads/            # Source PDFs (not tracked in git)
output/               # Generated themed PDFs (not tracked in git)
temp_images/          # Intermediate processing images (not tracked in git)
```

## Key Scripts

| Script | Purpose |
|--------|---------|
| `auto_extract_questions.py` | Extracts question boundaries from PDFs using text parsing |
| `ocr_pipeline.py` | Detects question markers using EasyOCR |
| `create_themed_pdfs.py` | Compiles themed PDFs from question mappings |
| `pdf_to_images.py` | Converts PDF pages to PNG images |
| `scan_questions.py` | Creates image strips for visual question identification |
| `check_pdfs.py` | Verifies PDF page counts and text extractability |

## Setup

Requires Python with the following dependencies:
- `PyMuPDF` (fitz) - PDF processing
- `easyocr` - Optical character recognition
- `Pillow` - Image processing
