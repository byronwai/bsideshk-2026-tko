import PyPDF2
import sys

pdf_path = r"d:\Qoder\TKO-workshop\notion\wp-solution-guide-to-ot-cybersecurity.pdf"

with open(pdf_path, 'rb') as f:
    reader = PyPDF2.PdfReader(f)
    print(f"Total pages: {len(reader.pages)}")
    print("="*70)
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text.strip():
            print(f"\n--- Page {i+1} ---")
            print(text)
