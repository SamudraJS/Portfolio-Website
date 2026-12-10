# Portfolio PDF Generator

Standalone PDF generator for **Samudra Jit Saha's** portfolio, matching the website's boxy monochrome aesthetic and `Lexend` typography without modifying any website source files.

## Outputs

- `Samudra_Jit_Saha_Portfolio_Landscape.pdf` — A4 Landscape (`297mm × 210mm`, 30 pages)
- `Samudra_Jit_Saha_Portfolio_Portrait.pdf` — A4 Portrait (`210mm × 297mm`, 30 pages)

## Features

- **Option B Spreads:** The 5 largest projects (*Decipede*, *Turtlebot*, *Bat-inspired Drone Perching*, *XENO CERES*, and *And more*) span 2 pages; all other 13 projects sit on 1 page.
- **Aspect-Ratio-Exact Collages:** Every project's images are packed in justified rows matching each photo's natural aspect ratio (zero cropping, zero distortion).
- **Exact Mid-Time GIF Frames:** All 12 animated `.gif` demos are extracted at their exact middle duration frame with full sequential frame compositing and marked with a `▶ DEMO` badge + clickable `Working Demo ↗` link.
- **Built-in Image Compression:** Diagrams/schematics use 4:4:4 chroma subsampling (`1900px`, Q88) while photos use `1500px`, Q82 (`--quality balanced`, default), cutting PDF size sharply without sacrificing crisp schematics or readability.
- **Clickable Hyperlinks:** Email, LinkedIn, Instagram, live web portfolio, paper DOIs, YouTube video, and internal Table of Contents / chapter navigation links are active in the PDF.

## Regenerating or Changing Theme

Run from the repository root:

```bash
# Default dark-grey theme, balanced compression, both Landscape and Portrait
python pdf_portfolio/generate_pdf.py

# Switch color theme (dark | light | slate)
python pdf_portfolio/generate_pdf.py --theme light
python pdf_portfolio/generate_pdf.py --theme slate

# Adjust image quality / file size (balanced | high | original)
python pdf_portfolio/generate_pdf.py --quality high

# Generate only one orientation
python pdf_portfolio/generate_pdf.py --orientation landscape

# Include all 14 images in "And more" (instead of the 11 engineering-curated items)
python pdf_portfolio/generate_pdf.py --include-all-more
```

You can also customize colors directly in the `THEMES` dictionary at the top of `generate_pdf.py`.
